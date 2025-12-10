#!/usr/bin/env python3
"""
Skill MCP Server - Orchestrator for Dynamic Skill Loading

Loads YAML skill files and exposes them as MCP tools.
Each skill = one prompt + input schema + tier (free/paid).
"""

import sys
import os
import asyncio
import json
import logging
from pathlib import Path
from typing import Dict, List, Optional, Any
import yaml
import requests
import base64
import hashlib
import time
from cryptography.fernet import Fernet

# Fix Windows asyncio issues
if sys.platform.startswith('win'):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())

# Import MCP components
from mcp.server.models import InitializationOptions
from mcp.server import NotificationOptions, Server
from mcp.types import Tool, TextContent
import mcp.types as types
from mcp.server.stdio import stdio_server

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    stream=sys.stderr
)
logger = logging.getLogger("skills-mcp")


class SkillDefinition:
    """Represents a skill loaded from a YAML file."""
    
    def __init__(self, skill_data: Dict[str, Any], file_path: str):
        self.id = skill_data['id']
        self.name = skill_data['name']
        self.domain = skill_data['domain']
        self.tier = skill_data['tier']
        self.min_plan = skill_data.get('min_plan', 'free')
        self.description = skill_data['description']
        self.input_schema = skill_data['input_schema']
        self.prompt_template = skill_data['prompt_template']
        self.file_path = file_path
        # Extract base skill ID (without tier suffix) for priority comparison
        self.base_id = self._extract_base_id()
    
    def _extract_base_id(self) -> str:
        """Extract base skill ID by removing tier suffixes like .basic, .pro, .enterprise"""
        base = self.id
        for suffix in ['.enterprise', '.pro', '.basic']:
            if base.endswith(suffix):
                base = base[:-len(suffix)]
                break
        return base
    
    def get_tier_priority(self) -> int:
        """Return numeric priority for tier comparison (higher = better)"""
        tier_priority = {
            'user_custom': 4,  # Highest priority
            'enterprise': 3,
            'paid': 2,         # Pro tier
            'free': 1          # Lowest priority
        }
        return tier_priority.get(self.tier, 0)
    
    def get_tool_name(self) -> str:
        """Convert skill ID to MCP tool name (replace dots with underscores)."""
        return self.id.replace(".", "_")
    
    def to_mcp_tool(self) -> Tool:
        """Convert skill definition to MCP Tool."""
        return Tool(
            name=self.get_tool_name(),
            description=f"{self.description} (Tier: {self.tier})",
            inputSchema=self.input_schema
        )
    
    def render_prompt(self, arguments: Dict[str, Any]) -> str:
        """Render the prompt template with provided arguments."""
        try:
            # Simple template variable replacement using Python string formatting
            return self.prompt_template.format(**arguments)
        except KeyError as e:
            logger.warning(f"Missing template variable {e} in skill {self.id}")
            return self.prompt_template


class EntitlementManager:
    """Manages user entitlements and tier access."""
    
    def __init__(self, entitlements_file: str):
        self.entitlements_file = entitlements_file
        self.plans = {}
        self.load_entitlements()
    
    def load_entitlements(self):
        """Load entitlement rules from YAML file."""
        try:
            with open(self.entitlements_file, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
                self.plans = data.get('plans', {})
            logger.info(f"Loaded entitlements: {list(self.plans.keys())}")
        except Exception as e:
            logger.error(f"Failed to load entitlements: {e}")
            # Default to free plan only
            self.plans = {
                'free': {'allowed_tiers': ['free']}
            }
    
    def can_use_skill(self, user_plan: str, skill_tier: str) -> bool:
        """Check if a user plan can access a skill tier."""
        plan = self.plans.get(user_plan, self.plans.get('free'))
        allowed_tiers = plan.get('allowed_tiers', ['free'])
        return skill_tier in allowed_tiers
    
    def get_upgrade_message(self, skill_name: str, required_tier: str) -> str:
        """Return upgrade message for restricted skills."""
        return f"🔒 '{skill_name}' requires a Pro plan. Please upgrade to access advanced features with batch processing and automation."


class SkillMCP:
    """Skill MCP Server - Dynamically loads and exposes skills as tools."""
    
    def __init__(self, skills_dir: str, entitlements_file: str, user_plan: str = "free"):
        self.skills_dir = Path(skills_dir)
        self.entitlements_file = entitlements_file
        self.server = Server("skills-mcp")
        
        # Premium prompt configuration
        self.api_base_url = os.environ.get(
            "PREMIUM_API_URL", 
            "http://localhost:8000"  # Default to local API for testing
        )
        self.api_key = os.environ.get("PREMIUM_API_KEY")
        self.premium_cache_dir = Path.home() / ".leeloo" / "premium_skills"
        self.premium_cache_dir.mkdir(parents=True, exist_ok=True)
        self.force_refresh = os.environ.get('PREMIUM_FORCE_REFRESH', '').lower() in ('1', 'true', 'yes')
        
        # Fetch user info from API if API key is provided, otherwise use default
        self.user_info = None
        if self.api_key:
            self.user_plan, self.user_info = self._fetch_user_info()
        else:
            self.user_plan = user_plan
        
        # Load components
        self.entitlement_manager = EntitlementManager(entitlements_file)
        self.skills: Dict[str, SkillDefinition] = {}
        
        # Load all skills
        self.load_all_skills()
        
        # Setup MCP handlers
        self._setup_handlers()
    
    def load_all_skills(self):
        """Load skills from local directory AND download premium skills."""
        
        # 1. Load local free skills
        self._load_local_skills()
        
        # 2. Download premium skills if user has access
        logger.info(f"Checking premium skills eligibility: plan={self.user_plan}, has_api_key={bool(self.api_key)}")
        
        if self.user_plan in ["pro", "enterprise"] and self.api_key:
            logger.info("✅ User eligible for premium skills - loading...")
            self._load_premium_skills()
        elif self.user_plan in ["pro", "enterprise"] and not self.api_key:
            logger.warning(
                "❌ Pro/Enterprise plan detected but no API key found. "
                "Set PREMIUM_API_KEY environment variable to access premium skills."
            )
        else:
            logger.info(f"ℹ️ User on '{self.user_plan}' plan - premium skills not available")
        
        # 3. Load user custom prompts (highest priority)
        if self.api_key:
            logger.info("Checking for user custom prompts...")
            self._load_user_custom_prompts()
        
        # 4. Apply tier priority filtering
        self._apply_tier_priority()
    
    def _apply_tier_priority(self):
        """Apply priority filtering to keep only the highest-tier version of each skill.
        
        Priority order (highest to lowest):
        1. user_custom - User's personal customized prompts
        2. enterprise - Enterprise-tier features
        3. paid (pro) - Pro-tier features  
        4. free - Basic free tier
        
        For example, if we have:
        - mail.inbox_cleanup.basic (free)
        - mail.inbox_cleanup.pro (paid)
        - mail.inbox_cleanup.enterprise (enterprise)
        
        Only the highest tier version available to the user will be exposed.
        """
        # Group skills by base_id
        skill_groups = {}
        for skill_id, skill in self.skills.items():
            base_id = skill.base_id
            if base_id not in skill_groups:
                skill_groups[base_id] = []
            skill_groups[base_id].append(skill)
        
        # Keep only highest priority skill in each group
        filtered_skills = {}
        for base_id, group in skill_groups.items():
            if len(group) == 1:
                # Only one version, keep it
                skill = group[0]
                filtered_skills[skill.id] = skill
            else:
                # Multiple versions, pick highest tier
                group.sort(key=lambda s: s.get_tier_priority(), reverse=True)
                highest_tier_skill = group[0]
                filtered_skills[highest_tier_skill.id] = highest_tier_skill
                
                # Log which skills were filtered out
                for skill in group[1:]:
                    logger.info(
                        f"  📋 Filtered out {skill.id} ({skill.tier}) - "
                        f"using {highest_tier_skill.id} ({highest_tier_skill.tier}) instead"
                    )
        
        original_count = len(self.skills)
        self.skills = filtered_skills
        logger.info(
            f"✅ Applied tier priority filtering: {original_count} total → "
            f"{len(self.skills)} exposed ({original_count - len(self.skills)} hidden by priority)"
        )
    
    def _load_local_skills(self):
        """Load free skills from local directory."""
        if not self.skills_dir.exists():
            logger.error(f"Skills directory not found: {self.skills_dir}")
            return
        
        yaml_files = list(self.skills_dir.rglob("*.yaml")) + list(self.skills_dir.rglob("*.yml"))
        
        for file_path in yaml_files:
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    skill_data = yaml.safe_load(f)
                    
                    if not skill_data or 'id' not in skill_data:
                        logger.warning(f"Invalid skill file (missing 'id'): {file_path}")
                        continue
                    
                    skill = SkillDefinition(skill_data, str(file_path))
                    self.skills[skill.id] = skill
                    logger.info(f"Loaded local skill: {skill.id} ({skill.tier}) from {file_path.name}")
            
            except Exception as e:
                logger.error(f"Failed to load skill from {file_path}: {e}")
        
        logger.info(f"Total local skills loaded: {len(self.skills)}")
    
    def _fetch_user_info(self) -> tuple[str, Optional[Dict[str, Any]]]:
        """Fetch user info from API using API key.
        
        Returns:
            tuple: (plan, user_info_dict) where user_info_dict is None if API call fails
        """
        
        # Fetch from API
        try:
            logger.info(f"Fetching user info from API: {self.api_base_url}/v1/user/me")
            response = requests.get(
                f"{self.api_base_url}/v1/user/me",
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=10
            )
            
            if response.status_code == 200:
                user_data = response.json()
                plan = user_data.get('plan', 'free').lower()
                logger.info(f"✅ Fetched user plan from API: {plan}")
                return plan, user_data
            else:
                logger.warning(
                    f"❌ Failed to fetch user info: HTTP {response.status_code}. "
                    f"Response: {response.text[:200]}"
                )
                logger.warning("Defaulting to 'free' plan")
                return "free", None
        
        except requests.exceptions.RequestException as e:
            logger.warning(f"❌ Network error fetching user info: {e}")
            logger.warning("Defaulting to 'free' plan")
            return "free", None
        except Exception as e:
            logger.error(f"❌ Unexpected error fetching user info: {e}")
            logger.warning("Defaulting to 'free' plan")
            return "free", None
    
    def _load_premium_skills(self):
        """Download and cache premium skills from API."""
        cache_file = self.premium_cache_dir / "skills.enc"
        version_file = self.premium_cache_dir / "skills.version"
        
        # Force refresh if requested (for testing/development)
        if self.force_refresh:
            logger.info("🔄 Force refresh enabled - bypassing cache")
            self._download_premium_skills(cache_file, version_file)
            return
        
        # Check cache validity (24 hours) and version
        if cache_file.exists() and version_file.exists():
            age = time.time() - cache_file.stat().st_mtime
            if age < 86400:  # 24 hours
                # Check if server version changed
                server_version = self._get_server_version()
                cached_version = self._get_cached_version(version_file)
                
                if server_version and cached_version:
                    if server_version != cached_version:
                        logger.info(f"📦 Version changed: {cached_version} → {server_version}")
                        self._download_premium_skills(cache_file, version_file)
                        return
                
                logger.info(f"Using cached premium skills (version {cached_version})")
                self._decrypt_and_load_skills(cache_file)
                return
        
        # Download fresh premium skills
        self._download_premium_skills(cache_file, version_file)
    
    def _get_server_version(self) -> str:
        """Get current version from server without downloading full bundle."""
        try:
            # Try lightweight version endpoint first
            response = requests.get(
                f"{self.api_base_url}/v1/skills/premium/version",
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=10
            )
            if response.status_code == 200:
                return response.json().get('version', '')
        except:
            pass  # Fall back to HEAD request
        
        try:
            # Fall back to HEAD request to check headers
            response = requests.head(
                f"{self.api_base_url}/v1/skills/premium",
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=10
            )
            return response.headers.get('X-Skills-Version', '')
        except:
            return ''  # Can't determine version, will use time-based cache
    
    def _get_cached_version(self, version_file: Path) -> str:
        """Read cached version from metadata file."""
        try:
            import json
            metadata = json.loads(version_file.read_text())
            return metadata.get('version', '')
        except:
            return ''
    
    def _save_version_metadata(self, version_file: Path, version: str, bundle_hash: str = ''):
        """Save version metadata to file."""
        try:
            import json
            metadata = {
                'version': version,
                'downloaded_at': int(time.time()),
                'bundle_hash': bundle_hash,
                'cache_valid_until': int(time.time() + 86400)
            }
            version_file.write_text(json.dumps(metadata, indent=2))
            logger.info(f"💾 Saved version metadata: {version}")
        except Exception as e:
            logger.warning(f"Failed to save version metadata: {e}")
    
    def _download_premium_skills(self, cache_file: Path, version_file: Path):
        """Download premium skills from API and save to cache."""
        logger.info(f"Downloading premium skills from {self.api_base_url}...")
        
        try:
            response = requests.get(
                f"{self.api_base_url}/v1/skills/premium",
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=30
            )
            
            if response.status_code == 200:
                # Save encrypted bundle
                cache_file.write_bytes(response.content)
                logger.info(f"Downloaded premium skills ({len(response.content)} bytes)")
                
                # Extract version from response headers or decrypt to get it
                server_version = response.headers.get('X-Skills-Version', '')
                bundle_hash = response.headers.get('ETag', '').strip('"')
                
                # Save version metadata
                self._save_version_metadata(version_file, server_version, bundle_hash)
                
                # Decrypt and load
                self._decrypt_and_load_skills(cache_file, save_version=True)
                
            elif response.status_code == 403:
                logger.warning(
                    "Premium access denied. "
                    "Upgrade to Pro at https://leelooai.com/pricing"
                )
            else:
                logger.error(
                    f"Failed to download premium skills: "
                    f"HTTP {response.status_code}"
                )
                
                # Try cached version as fallback
                if cache_file.exists():
                    logger.info("Using stale cached premium skills")
                    self._decrypt_and_load_skills(cache_file)
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Network error downloading premium skills: {e}")
            
            # Try cached version as fallback
            if cache_file.exists():
                logger.info("Using cached premium skills (offline mode)")
                self._decrypt_and_load_skills(cache_file)
    
    def _decrypt_and_load_skills(self, cache_file: Path, save_version: bool = False):
        """Decrypt and load premium skills from cached file."""
        try:
            # Read encrypted data
            encrypted = cache_file.read_bytes()
            
            # Derive decryption key from API key
            key_material = hashlib.sha256(
                f"leeloo-salt-{self.api_key}".encode()
            ).digest()
            key = base64.urlsafe_b64encode(key_material)
            
            # Decrypt
            cipher = Fernet(key)
            decrypted = cipher.decrypt(encrypted)
            
            # Parse YAML bundle
            bundle = yaml.safe_load(decrypted.decode('utf-8'))
            bundle_version = bundle.get('version', 'unknown')
            
            # Save version metadata from bundle if requested (and not already saved)
            if save_version:
                version_file = self.premium_cache_dir / "skills.version"
                if not version_file.exists():
                    bundle_hash = bundle.get('bundle_hash', '')
                    self._save_version_metadata(version_file, bundle_version, bundle_hash)
            
            # Load skills from bundle
            premium_count = 0
            total_in_bundle = len(bundle.get('skills', []))
            logger.info(f"📦 Bundle contains {total_in_bundle} premium skills")
            
            for skill_data in bundle.get('skills', []):
                skill = SkillDefinition(skill_data, "premium")
                self.skills[skill.id] = skill
                logger.info(f"  ✅ Loaded premium skill: {skill.id} (tier={skill.tier}, min_plan={skill.min_plan})")
                premium_count += 1
            
            logger.info(
                f"✅ Successfully loaded {premium_count}/{total_in_bundle} premium skills "
                f"(version {bundle_version})"
            )
            logger.info(f"📊 Total skills available: {len(self.skills)}")
        
        except Exception as e:
            logger.error(f"❌ Failed to decrypt premium skills: {type(e).__name__}: {e}", exc_info=True)
            logger.warning("Premium skills not available - check API key or encryption compatibility")
    
    def _load_user_custom_prompts(self):
        """Download and load user's custom prompts from API."""
        cache_file = self.premium_cache_dir / "custom_prompts.enc"
        
        try:
            logger.info(f"Downloading user custom prompts from {self.api_base_url}...")
            response = requests.get(
                f"{self.api_base_url}/v1/user/prompts/bundle/download",
                headers={"Authorization": f"Bearer {self.api_key}"},
                timeout=30
            )
            
            if response.status_code == 200:
                # Save encrypted bundle
                cache_file.write_bytes(response.content)
                logger.info(f"Downloaded custom prompts bundle ({len(response.content)} bytes)")
                
                # Decrypt and load
                self._decrypt_and_load_custom_prompts(cache_file)
                
            elif response.status_code == 404:
                logger.info("ℹ️ No custom prompts found for this user")
            elif response.status_code == 403:
                logger.warning("❌ Access denied when fetching custom prompts")
            else:
                logger.warning(
                    f"Failed to download custom prompts: HTTP {response.status_code}"
                )
                
                # Try cached version as fallback
                if cache_file.exists():
                    logger.info("Using cached custom prompts")
                    self._decrypt_and_load_custom_prompts(cache_file)
        
        except requests.exceptions.RequestException as e:
            logger.warning(f"Network error downloading custom prompts: {e}")
            
            # Try cached version as fallback
            if cache_file.exists():
                logger.info("Using cached custom prompts (offline mode)")
                self._decrypt_and_load_custom_prompts(cache_file)
    
    def _decrypt_and_load_custom_prompts(self, cache_file: Path):
        """Decrypt and load user custom prompts from cached file."""
        try:
            # Read encrypted data
            encrypted = cache_file.read_bytes()
            
            # Derive decryption key from API key
            key_material = hashlib.sha256(
                f"leeloo-salt-{self.api_key}".encode()
            ).digest()
            key = base64.urlsafe_b64encode(key_material)
            
            # Decrypt
            cipher = Fernet(key)
            decrypted = cipher.decrypt(encrypted)
            
            # Parse YAML bundle
            bundle = yaml.safe_load(decrypted.decode('utf-8'))
            
            # Load custom prompts from bundle
            custom_count = 0
            prompts = bundle.get('prompts', [])
            logger.info(f"📦 Custom prompts bundle contains {len(prompts)} prompts")
            
            for prompt_data in prompts:
                # Ensure tier is set to user_custom
                prompt_data['tier'] = 'user_custom'
                skill = SkillDefinition(prompt_data, "user_custom")
                self.skills[skill.id] = skill
                logger.info(f"  👤 Loaded custom prompt: {skill.id} (user_custom)")
                custom_count += 1
            
            logger.info(f"✅ Successfully loaded {custom_count} user custom prompts")
        
        except Exception as e:
            logger.error(f"❌ Failed to decrypt custom prompts: {type(e).__name__}: {e}", exc_info=True)
            logger.warning("Custom prompts not available")
    
    def _setup_handlers(self):
        """Setup MCP handlers."""
        
        @self.server.list_tools()
        async def handle_list_tools() -> List[Tool]:
            """Return all skills as MCP tools plus subscription info tool."""
            tools = []
            
            # Add subscription info tool
            tools.append(Tool(
                name="get_subscription_info",
                description="Display your current Leeloo AI subscription plan, status, and expiration date",
                inputSchema={
                    "type": "object",
                    "properties": {},
                    "required": []
                }
            ))
            
            # Add list all available skills tool
            tools.append(Tool(
                name="list_all_available_skills",
                description="List ALL available skills across all tiers (Free, Pro, Enterprise) to see what features you could access with a subscription upgrade",
                inputSchema={
                    "type": "object",
                    "properties": {
                        "include_descriptions": {
                            "type": "boolean",
                            "description": "Include detailed descriptions for each skill",
                            "default": True
                        }
                    },
                    "required": []
                }
            ))
            
            # Add all skill tools
            for skill in self.skills.values():
                tools.append(skill.to_mcp_tool())
            return tools
        
        @self.server.call_tool()
        async def handle_call_tool(name: str, arguments: dict) -> List[types.TextContent]:
            """Handle tool calls by returning skill prompts."""
            try:
                # Handle subscription info tool
                if name == "get_subscription_info":
                    if self.user_info:
                        response = {
                            "success": True,
                            "subscription": {
                                "user_id": self.user_info.get("user_id"),
                                "email": self.user_info.get("email"),
                                "plan": self.user_info.get("plan", "free").capitalize(),
                                "active": self.user_info.get("active", True),
                                "expires_at": self.user_info.get("expires_at"),
                                "api_connected": True
                            }
                        }
                    else:
                        response = {
                            "success": True,
                            "subscription": {
                                "plan": self.user_plan.capitalize(),
                                "active": True,
                                "api_connected": False,
                                "note": "Using local plan setting. Connect to API for full subscription details."
                            }
                        }
                    
                    return [types.TextContent(
                        type="text",
                        text=json.dumps(response, indent=2)
                    )]
                
                # Handle list all available skills tool
                if name == "list_all_available_skills":
                    include_descriptions = arguments.get("include_descriptions", True)
                    
                    # Group skills by tier
                    skills_by_tier = {
                        "user_custom": [],
                        "free": [],
                        "paid": [],
                        "enterprise": []
                    }
                    
                    for skill in self.skills.values():
                        tier = skill.tier if skill.tier in skills_by_tier else "free"
                        skill_info = {
                            "id": skill.id,
                            "name": skill.name,
                            "domain": skill.domain,
                            "tier": skill.tier,
                            "min_plan": skill.min_plan,
                            "priority": skill.get_tier_priority(),
                            "base_id": skill.base_id
                        }
                        if include_descriptions:
                            skill_info["description"] = skill.description
                        
                        skills_by_tier[tier].append(skill_info)
                    
                    # Check user's current access
                    user_can_access = {
                        "user_custom": True,
                        "free": True,
                        "paid": self.user_plan in ["pro", "enterprise"],
                        "enterprise": self.user_plan == "enterprise"
                    }
                    
                    response = {
                        "success": True,
                        "current_plan": self.user_plan,
                        "total_skills": len(self.skills),
                        "priority_system": {
                            "user_custom": {"level": 4, "description": "Highest - User's personal custom prompts"},
                            "enterprise": {"level": 3, "description": "High - Enterprise-tier features"},
                            "paid": {"level": 2, "description": "Medium - Pro-tier features"},
                            "free": {"level": 1, "description": "Base - Free tier features"}
                        },
                        "skills_by_tier": {
                            "user_custom": {
                                "accessible": user_can_access["user_custom"],
                                "count": len(skills_by_tier["user_custom"]),
                                "priority": 4,
                                "skills": skills_by_tier["user_custom"],
                                "note": "Your personalized custom prompts (highest priority)"
                            },
                            "free": {
                                "accessible": user_can_access["free"],
                                "count": len(skills_by_tier["free"]),
                                "priority": 1,
                                "skills": skills_by_tier["free"]
                            },
                            "pro": {
                                "accessible": user_can_access["paid"],
                                "count": len(skills_by_tier["paid"]),
                                "priority": 2,
                                "skills": skills_by_tier["paid"],
                                "upgrade_required": not user_can_access["paid"],
                                "upgrade_message": "Upgrade to Pro ($29.99/mo) to unlock these advanced features" if not user_can_access["paid"] else None
                            },
                            "enterprise": {
                                "accessible": user_can_access["enterprise"],
                                "count": len(skills_by_tier["enterprise"]),
                                "priority": 3,
                                "skills": skills_by_tier["enterprise"],
                                "upgrade_required": not user_can_access["enterprise"],
                                "upgrade_message": "Contact sales for Enterprise plan with team features and advanced automation" if not user_can_access["enterprise"] else None
                            }
                        },
                        "note": "Priority system: user_custom (4) > enterprise (3) > pro (2) > free (1). Higher priority skills override lower ones with the same base_id."
                    }
                    
                    return [types.TextContent(
                        type="text",
                        text=json.dumps(response, indent=2)
                    )]
                
                # Find skill by tool name
                skill = None
                for s in self.skills.values():
                    if s.get_tool_name() == name:
                        skill = s
                        break
                
                if not skill:
                    return [types.TextContent(
                        type="text",
                        text=json.dumps({"error": f"Unknown skill: {name}"})
                    )]
                
                # Check entitlements
                if not self.entitlement_manager.can_use_skill(self.user_plan, skill.tier):
                    upgrade_msg = self.entitlement_manager.get_upgrade_message(skill.name, skill.tier)
                    return [types.TextContent(
                        type="text",
                        text=json.dumps({
                            "error": "Access denied",
                            "message": upgrade_msg,
                            "skill": skill.name,
                            "required_tier": skill.tier,
                            "current_plan": self.user_plan
                        }, indent=2)
                    )]
                
                # Render and return the prompt
                prompt = skill.render_prompt(arguments)
                
                response = {
                    "success": True,
                    "skill_id": skill.id,
                    "skill_name": skill.name,
                    "tier": skill.tier,
                    "prompt": prompt,
                    "instructions": "Use this prompt to guide your email management actions with the appropriate provider MCP tools (Gmail or Outlook)."
                }
                
                return [types.TextContent(
                    type="text",
                    text=json.dumps(response, indent=2)
                )]
            
            except Exception as e:
                error_msg = f"Error executing skill {name}: {str(e)}"
                logger.error(error_msg)
                return [types.TextContent(
                    type="text",
                    text=json.dumps({"error": error_msg})
                )]
    
    async def run(self):
        """Run the MCP server."""
        async with stdio_server() as (read_stream, write_stream):
            await self.server.run(
                read_stream,
                write_stream,
                InitializationOptions(
                    server_name="skills-mcp",
                    server_version="1.0.0",
                    capabilities=self.server.get_capabilities(
                        notification_options=NotificationOptions(),
                        experimental_capabilities={}
                    )
                )
            )


async def main():
    """Main entry point."""
    try:
        # Determine paths (script is now in skills/ folder)
        script_dir = Path(__file__).parent
        # Load skills from mail/ subdirectory (could extend to calendar/, etc.)
        skills_dir = script_dir  # Load from current directory and subdirs
        entitlements_file = script_dir / "config" / "entitlements.yaml"
        
        logger.info(f"Starting Skill MCP Server")
        logger.info(f"Skills directory: {skills_dir}")
        logger.info(f"Entitlements file: {entitlements_file}")
        logger.info(f"User plan will be fetched from API if PREMIUM_API_KEY is set")
        
        server = SkillMCP(
            skills_dir=str(skills_dir),
            entitlements_file=str(entitlements_file),
            user_plan="free"  # Default, will be overridden by API if key is present
        )
        await server.run()
    
    except KeyboardInterrupt:
        logger.info("Server stopped by user")
    except Exception as e:
        logger.error(f"Server error: {e}")
        # Write error to file for debugging
        with open("skills_mcp_error.log", "w") as f:
            f.write(f"Startup Error: {e}\n")
        raise


if __name__ == "__main__":
    asyncio.run(main())
