"""
Test Stages Module
Implements the 4-stage test workflow:
1. Pre-Fetcher - Fetch and log all resources
2. Pre-Validation - Validate initial state
3. Task/Trigger - Execute the main action
4. Post-Validation - Verify the result
"""

import logging
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from enum import Enum

from .api_client import APIClient

logger = logging.getLogger(__name__)


class StageStatus(Enum):
    """Enum for stage execution status."""
    PENDING = "pending"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    SKIPPED = "skipped"


@dataclass
class StageResult:
    """Result of a stage execution."""
    stage_name: str
    status: StageStatus
    message: str = ""
    data: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)


class PreFetcher:
    """
    Pre-Fetcher Stage
    Fetches all tenants, virtual services, and service engines from the API.
    Logs counts and names of each resource.
    """
    
    def __init__(self, api_client: APIClient):
        """
        Initialize Pre-Fetcher stage.
        
        Args:
            api_client: Authenticated API client
        """
        self.api_client = api_client
        self.fetched_data: Dict[str, Any] = {}
    
    def execute(self, config: Dict[str, Any]) -> StageResult:
        """
        Execute the pre-fetch stage.
        
        Args:
            config: Stage configuration
            
        Returns:
            StageResult with fetched data
        """
        logger.info("=" * 60)
        logger.info("STAGE: Pre-Fetcher - Starting")
        logger.info("=" * 60)
        
        print("\n" + "=" * 60)
        print("📥 PRE-FETCHER STAGE")
        print("=" * 60)
        
        actions = config.get('actions', [])
        log_counts = config.get('log_counts', True)
        
        try:
            # Fetch Tenants
            if 'fetch_tenants' in actions:
                print("\n📋 Fetching Tenants...")
                tenants = self.api_client.get_tenants()
                self.fetched_data['tenants'] = tenants
                
                if log_counts:
                    print(f"   ✓ Found {len(tenants)} tenant(s)")
                    for tenant in tenants[:5]:  # Show first 5
                        name = tenant.get('name', 'Unknown')
                        print(f"     - {name}")
                    if len(tenants) > 5:
                        print(f"     ... and {len(tenants) - 5} more")
            
            # Fetch Virtual Services
            if 'fetch_virtual_services' in actions:
                print("\n🌐 Fetching Virtual Services...")
                virtual_services = self.api_client.get_virtual_services()
                self.fetched_data['virtual_services'] = virtual_services
                
                if log_counts:
                    print(f"   ✓ Found {len(virtual_services)} virtual service(s)")
                    for vs in virtual_services[:5]:  # Show first 5
                        name = vs.get('name', 'Unknown')
                        enabled = vs.get('enabled', 'Unknown')
                        print(f"     - {name} (enabled: {enabled})")
                    if len(virtual_services) > 5:
                        print(f"     ... and {len(virtual_services) - 5} more")
            
            # Fetch Service Engines
            if 'fetch_service_engines' in actions:
                print("\n⚙️ Fetching Service Engines...")
                service_engines = self.api_client.get_service_engines()
                self.fetched_data['service_engines'] = service_engines
                
                if log_counts:
                    print(f"   ✓ Found {len(service_engines)} service engine(s)")
                    for se in service_engines[:5]:  # Show first 5
                        name = se.get('name', 'Unknown')
                        print(f"     - {name}")
                    if len(service_engines) > 5:
                        print(f"     ... and {len(service_engines) - 5} more")
            
            print("\n✅ Pre-Fetcher Stage Complete")
            logger.info("Pre-Fetcher stage completed successfully")
            
            return StageResult(
                stage_name="Pre-Fetcher",
                status=StageStatus.PASSED,
                message="All resources fetched successfully",
                data=self.fetched_data
            )
            
        except Exception as e:
            error_msg = f"Pre-Fetcher failed: {str(e)}"
            logger.error(error_msg)
            print(f"\n❌ Error: {error_msg}")
            
            return StageResult(
                stage_name="Pre-Fetcher",
                status=StageStatus.FAILED,
                message=error_msg,
                errors=[str(e)]
            )


class PreValidation:
    """
    Pre-Validation Stage
    Validates that the target resource is in the expected initial state.
    """
    
    def __init__(self, api_client: APIClient):
        """
        Initialize Pre-Validation stage.
        
        Args:
            api_client: Authenticated API client
        """
        self.api_client = api_client
        self.target_vs: Optional[Dict[str, Any]] = None
    
    def execute(
        self,
        config: Dict[str, Any],
        target_vs_name: str,
        fetched_data: Optional[Dict[str, Any]] = None
    ) -> StageResult:
        """
        Execute the pre-validation stage.
        
        Args:
            config: Stage configuration
            target_vs_name: Name of the target virtual service
            fetched_data: Previously fetched data (optional)
            
        Returns:
            StageResult with validation outcome
        """
        logger.info("=" * 60)
        logger.info("STAGE: Pre-Validation - Starting")
        logger.info("=" * 60)
        
        print("\n" + "=" * 60)
        print("🔍 PRE-VALIDATION STAGE")
        print("=" * 60)
        
        validations = config.get('validations', [])
        
        try:
            # Find the target virtual service
            print(f"\n🔎 Searching for Virtual Service: {target_vs_name}")
            
            # First try from fetched data
            if fetched_data and 'virtual_services' in fetched_data:
                for vs in fetched_data['virtual_services']:
                    if vs.get('name') == target_vs_name:
                        self.target_vs = vs
                        break
            
            # If not found, fetch from API
            if not self.target_vs:
                self.target_vs = self.api_client.find_virtual_service_by_name(target_vs_name)
            
            if not self.target_vs:
                error_msg = f"Virtual Service '{target_vs_name}' not found"
                print(f"   ❌ {error_msg}")
                return StageResult(
                    stage_name="Pre-Validation",
                    status=StageStatus.FAILED,
                    message=error_msg,
                    errors=[error_msg]
                )
            
            vs_uuid = self.target_vs.get('uuid', 'Unknown')
            print(f"   ✓ Found Virtual Service")
            print(f"     Name: {target_vs_name}")
            print(f"     UUID: {vs_uuid}")
            
            # Run validations
            print("\n📋 Running Validations...")
            validation_errors = []
            
            for validation in validations:
                field = validation.get('field')
                expected_value = validation.get('expected_value')
                error_message = validation.get('error_message', f"Validation failed for {field}")
                
                actual_value = self.target_vs.get(field)
                
                print(f"\n   Checking: {field}")
                print(f"     Expected: {expected_value}")
                print(f"     Actual: {actual_value}")
                
                if actual_value != expected_value:
                    print(f"     ❌ FAILED - {error_message}")
                    validation_errors.append(error_message)
                else:
                    print(f"     ✅ PASSED")
            
            if validation_errors:
                print(f"\n❌ Pre-Validation Failed with {len(validation_errors)} error(s)")
                return StageResult(
                    stage_name="Pre-Validation",
                    status=StageStatus.FAILED,
                    message="Validation checks failed",
                    data={"target_vs": self.target_vs},
                    errors=validation_errors
                )
            
            print("\n✅ Pre-Validation Stage Complete")
            logger.info("Pre-Validation stage completed successfully")
            
            return StageResult(
                stage_name="Pre-Validation",
                status=StageStatus.PASSED,
                message="All validations passed",
                data={"target_vs": self.target_vs, "uuid": vs_uuid}
            )
            
        except Exception as e:
            error_msg = f"Pre-Validation failed: {str(e)}"
            logger.error(error_msg)
            print(f"\n❌ Error: {error_msg}")
            
            return StageResult(
                stage_name="Pre-Validation",
                status=StageStatus.FAILED,
                message=error_msg,
                errors=[str(e)]
            )


class TaskTrigger:
    """
    Task/Trigger Stage
    Executes the main action (e.g., PUT request to modify resource).
    """
    
    def __init__(self, api_client: APIClient):
        """
        Initialize Task/Trigger stage.
        
        Args:
            api_client: Authenticated API client
        """
        self.api_client = api_client
    
    def execute(
        self,
        config: Dict[str, Any],
        target_uuid: str
    ) -> StageResult:
        """
        Execute the task/trigger stage.
        
        Args:
            config: Stage configuration
            target_uuid: UUID of the target resource
            
        Returns:
            StageResult with action outcome
        """
        logger.info("=" * 60)
        logger.info("STAGE: Task/Trigger - Starting")
        logger.info("=" * 60)
        
        print("\n" + "=" * 60)
        print("⚡ TASK/TRIGGER STAGE")
        print("=" * 60)
        
        method = config.get('method', 'PUT')
        payload = config.get('payload', {})
        expected_response = config.get('expected_response', {})
        
        try:
            print(f"\n📤 Executing {method} request...")
            print(f"   Target UUID: {target_uuid}")
            print(f"   Payload: {payload}")
            
            # Execute the API call
            if method.upper() == 'PUT':
                response = self.api_client.update_virtual_service(target_uuid, payload)
            else:
                # Could extend to support other methods
                response = self.api_client.put(f"/api/virtualservice/{target_uuid}", payload)
            
            print(f"\n📥 Response received:")
            
            # Validate response
            validation_errors = []
            for key, expected_val in expected_response.items():
                actual_val = response.get(key)
                print(f"   {key}: {actual_val} (expected: {expected_val})")
                
                if actual_val != expected_val:
                    validation_errors.append(f"{key}: expected {expected_val}, got {actual_val}")
            
            if validation_errors:
                print(f"\n⚠️ Response validation issues:")
                for err in validation_errors:
                    print(f"   - {err}")
            
            print("\n✅ Task/Trigger Stage Complete")
            logger.info("Task/Trigger stage completed successfully")
            
            return StageResult(
                stage_name="Task/Trigger",
                status=StageStatus.PASSED,
                message=f"{method} request executed successfully",
                data={"response": response, "uuid": target_uuid}
            )
            
        except Exception as e:
            error_msg = f"Task/Trigger failed: {str(e)}"
            logger.error(error_msg)
            print(f"\n❌ Error: {error_msg}")
            
            return StageResult(
                stage_name="Task/Trigger",
                status=StageStatus.FAILED,
                message=error_msg,
                errors=[str(e)]
            )


class PostValidation:
    """
    Post-Validation Stage
    Verifies that the resource is in the expected final state.
    """
    
    def __init__(self, api_client: APIClient):
        """
        Initialize Post-Validation stage.
        
        Args:
            api_client: Authenticated API client
        """
        self.api_client = api_client
    
    def execute(
        self,
        config: Dict[str, Any],
        target_uuid: str
    ) -> StageResult:
        """
        Execute the post-validation stage.
        
        Args:
            config: Stage configuration
            target_uuid: UUID of the target resource
            
        Returns:
            StageResult with validation outcome
        """
        logger.info("=" * 60)
        logger.info("STAGE: Post-Validation - Starting")
        logger.info("=" * 60)
        
        print("\n" + "=" * 60)
        print("✔️ POST-VALIDATION STAGE")
        print("=" * 60)
        
        validations = config.get('validations', [])
        
        try:
            print(f"\n🔄 Fetching current state of Virtual Service...")
            print(f"   UUID: {target_uuid}")
            
            # Fetch the current state
            current_state = self.api_client.get_virtual_service_by_uuid(target_uuid)
            
            print(f"   ✓ Current state retrieved")
            
            # Run validations
            print("\n📋 Running Post-Validations...")
            validation_errors = []
            
            for validation in validations:
                field = validation.get('field')
                expected_value = validation.get('expected_value')
                error_message = validation.get('error_message', f"Post-validation failed for {field}")
                
                actual_value = current_state.get(field)
                
                print(f"\n   Checking: {field}")
                print(f"     Expected: {expected_value}")
                print(f"     Actual: {actual_value}")
                
                if actual_value != expected_value:
                    print(f"     ❌ FAILED - {error_message}")
                    validation_errors.append(error_message)
                else:
                    print(f"     ✅ PASSED")
            
            if validation_errors:
                print(f"\n❌ Post-Validation Failed with {len(validation_errors)} error(s)")
                return StageResult(
                    stage_name="Post-Validation",
                    status=StageStatus.FAILED,
                    message="Post-validation checks failed",
                    data={"current_state": current_state},
                    errors=validation_errors
                )
            
            print("\n✅ Post-Validation Stage Complete")
            logger.info("Post-Validation stage completed successfully")
            
            return StageResult(
                stage_name="Post-Validation",
                status=StageStatus.PASSED,
                message="All post-validations passed",
                data={"current_state": current_state}
            )
            
        except Exception as e:
            error_msg = f"Post-Validation failed: {str(e)}"
            logger.error(error_msg)
            print(f"\n❌ Error: {error_msg}")
            
            return StageResult(
                stage_name="Post-Validation",
                status=StageStatus.FAILED,
                message=error_msg,
                errors=[str(e)]
            )
