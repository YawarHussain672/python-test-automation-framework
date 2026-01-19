"""
Test Executor Module
Handles parallel execution of test cases using ThreadPoolExecutor.
Orchestrates the 4-stage workflow for each test case.
"""

import logging
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import Dict, Any, List, Optional
from dataclasses import dataclass, field
from datetime import datetime

from .api_client import APIClient
from .stages import (
    PreFetcher, PreValidation, TaskTrigger, PostValidation,
    StageResult, StageStatus
)
from .mock_connections import run_mock_connection_tests

logger = logging.getLogger(__name__)


@dataclass
class TestCaseResult:
    """Result of a complete test case execution."""
    test_name: str
    status: str
    start_time: datetime
    end_time: datetime
    duration_seconds: float
    stage_results: List[StageResult] = field(default_factory=list)
    error: Optional[str] = None
    
    def __str__(self) -> str:
        status_icon = "✅" if self.status == "PASSED" else "❌"
        return f"{status_icon} {self.test_name}: {self.status} ({self.duration_seconds:.2f}s)"


class TestExecutor:
    """
    Executes test cases in parallel using ThreadPoolExecutor.
    Manages the complete test workflow including authentication and stage execution.
    """
    
    def __init__(
        self,
        api_config: Dict[str, Any],
        auth_config: Dict[str, Any],
        execution_config: Dict[str, Any]
    ):
        """
        Initialize the test executor.
        
        Args:
            api_config: API configuration
            auth_config: Authentication configuration
            execution_config: Execution settings
        """
        self.api_config = api_config
        self.auth_config = auth_config
        self.max_workers = execution_config.get('max_workers', 4)
        self.parallel_enabled = execution_config.get('parallel_enabled', True)
        
        self.base_url = api_config.get('base_url', '')
        self.timeout = api_config.get('timeout', 30)
        self.retry_count = api_config.get('retry_count', 3)
        
        logger.info(f"Test Executor initialized (parallel={self.parallel_enabled}, workers={self.max_workers})")
    
    def _create_api_client(self) -> APIClient:
        """
        Create and authenticate a new API client.
        
        Returns:
            Authenticated APIClient instance
        """
        client = APIClient(
            base_url=self.base_url,
            timeout=self.timeout,
            retry_count=self.retry_count
        )
        
        username = self.auth_config.get('username')
        password = self.auth_config.get('password')
        
        # Register (will succeed or indicate user exists)
        client.register(username, password)
        
        # Login to get token
        client.login(username, password)
        
        return client
    
    def execute_test_case(
        self,
        test_case: Dict[str, Any],
        mock_config: Optional[Dict[str, Any]] = None
    ) -> TestCaseResult:
        """
        Execute a single test case through all 4 stages.
        
        Args:
            test_case: Test case configuration
            mock_config: Mock connection configuration (optional)
            
        Returns:
            TestCaseResult with all stage outcomes
        """
        test_name = test_case.get('name', 'Unknown Test')
        start_time = datetime.now()
        stage_results: List[StageResult] = []
        
        print("\n" + "=" * 70)
        print(f"🧪 EXECUTING TEST CASE: {test_name}")
        print("=" * 70)
        
        logger.info(f"Starting test case: {test_name}")
        
        try:
            # Create authenticated API client for this test
            api_client = self._create_api_client()
            print("✓ API client authenticated")
            
            # Run mock connection tests if configured
            if mock_config:
                print("\n📡 Running Mock Connection Tests...")
                run_mock_connection_tests(mock_config)
            
            # Get target virtual service name
            target_config = test_case.get('target', {})
            target_vs_name = target_config.get('virtual_service_name')
            
            stages_config = test_case.get('stages', {})
            
            # Stage 1: Pre-Fetcher
            pre_fetcher_config = stages_config.get('pre_fetcher', {})
            if pre_fetcher_config.get('enabled', True):
                pre_fetcher = PreFetcher(api_client)
                result = pre_fetcher.execute(pre_fetcher_config)
                stage_results.append(result)
                fetched_data = result.data
                
                if result.status == StageStatus.FAILED:
                    raise Exception(f"Pre-Fetcher failed: {result.message}")
            else:
                fetched_data = {}
                print("\n⏭️ Pre-Fetcher stage skipped (disabled)")
            
            # Stage 2: Pre-Validation
            pre_validation_config = stages_config.get('pre_validation', {})
            if pre_validation_config.get('enabled', True):
                pre_validation = PreValidation(api_client)
                result = pre_validation.execute(
                    pre_validation_config,
                    target_vs_name,
                    fetched_data
                )
                stage_results.append(result)
                
                if result.status == StageStatus.FAILED:
                    raise Exception(f"Pre-Validation failed: {result.message}")
                
                target_uuid = result.data.get('uuid')
            else:
                print("\n⏭️ Pre-Validation stage skipped (disabled)")
                # Need to find UUID if pre-validation skipped
                vs = api_client.find_virtual_service_by_name(target_vs_name)
                target_uuid = vs.get('uuid') if vs else None
            
            if not target_uuid:
                raise Exception(f"Could not find UUID for virtual service: {target_vs_name}")
            
            # Stage 3: Task/Trigger
            task_trigger_config = stages_config.get('task_trigger', {})
            if task_trigger_config.get('enabled', True):
                task_trigger = TaskTrigger(api_client)
                result = task_trigger.execute(task_trigger_config, target_uuid)
                stage_results.append(result)
                
                if result.status == StageStatus.FAILED:
                    raise Exception(f"Task/Trigger failed: {result.message}")
            else:
                print("\n⏭️ Task/Trigger stage skipped (disabled)")
            
            # Stage 4: Post-Validation
            post_validation_config = stages_config.get('post_validation', {})
            if post_validation_config.get('enabled', True):
                post_validation = PostValidation(api_client)
                result = post_validation.execute(post_validation_config, target_uuid)
                stage_results.append(result)
                
                if result.status == StageStatus.FAILED:
                    raise Exception(f"Post-Validation failed: {result.message}")
            else:
                print("\n⏭️ Post-Validation stage skipped (disabled)")
            
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            print("\n" + "=" * 70)
            print(f"✅ TEST CASE PASSED: {test_name} ({duration:.2f}s)")
            print("=" * 70)
            
            return TestCaseResult(
                test_name=test_name,
                status="PASSED",
                start_time=start_time,
                end_time=end_time,
                duration_seconds=duration,
                stage_results=stage_results
            )
            
        except Exception as e:
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()
            
            logger.error(f"Test case failed: {test_name} - {str(e)}")
            
            print("\n" + "=" * 70)
            print(f"❌ TEST CASE FAILED: {test_name}")
            print(f"   Error: {str(e)}")
            print("=" * 70)
            
            return TestCaseResult(
                test_name=test_name,
                status="FAILED",
                start_time=start_time,
                end_time=end_time,
                duration_seconds=duration,
                stage_results=stage_results,
                error=str(e)
            )
    
    def execute_parallel(
        self,
        test_cases: List[Dict[str, Any]],
        mock_config: Optional[Dict[str, Any]] = None
    ) -> List[TestCaseResult]:
        """
        Execute multiple test cases in parallel.
        
        Args:
            test_cases: List of test case configurations
            mock_config: Mock connection configuration (optional)
            
        Returns:
            List of TestCaseResult objects
        """
        if not test_cases:
            logger.warning("No test cases to execute")
            return []
        
        print("\n" + "█" * 70)
        print("🚀 STARTING PARALLEL TEST EXECUTION")
        print(f"   Test Cases: {len(test_cases)}")
        print(f"   Max Workers: {self.max_workers}")
        print("█" * 70)
        
        start_time = time.time()
        results: List[TestCaseResult] = []
        
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            # Submit all test cases
            future_to_test = {
                executor.submit(
                    self.execute_test_case, 
                    test_case, 
                    mock_config
                ): test_case
                for test_case in test_cases
            }
            
            # Collect results as they complete
            for future in as_completed(future_to_test):
                test_case = future_to_test[future]
                try:
                    result = future.result()
                    results.append(result)
                except Exception as e:
                    logger.error(f"Test case execution error: {e}")
                    results.append(TestCaseResult(
                        test_name=test_case.get('name', 'Unknown'),
                        status="ERROR",
                        start_time=datetime.now(),
                        end_time=datetime.now(),
                        duration_seconds=0,
                        error=str(e)
                    ))
        
        total_duration = time.time() - start_time
        
        # Print summary
        self._print_summary(results, total_duration)
        
        return results
    
    def execute_sequential(
        self,
        test_cases: List[Dict[str, Any]],
        mock_config: Optional[Dict[str, Any]] = None
    ) -> List[TestCaseResult]:
        """
        Execute test cases sequentially (one at a time).
        
        Args:
            test_cases: List of test case configurations
            mock_config: Mock connection configuration (optional)
            
        Returns:
            List of TestCaseResult objects
        """
        if not test_cases:
            logger.warning("No test cases to execute")
            return []
        
        print("\n" + "█" * 70)
        print("🚀 STARTING SEQUENTIAL TEST EXECUTION")
        print(f"   Test Cases: {len(test_cases)}")
        print("█" * 70)
        
        start_time = time.time()
        results: List[TestCaseResult] = []
        
        for test_case in test_cases:
            result = self.execute_test_case(test_case, mock_config)
            results.append(result)
        
        total_duration = time.time() - start_time
        
        # Print summary
        self._print_summary(results, total_duration)
        
        return results
    
    def execute(
        self,
        test_cases: List[Dict[str, Any]],
        mock_config: Optional[Dict[str, Any]] = None
    ) -> List[TestCaseResult]:
        """
        Execute test cases using configured execution mode.
        
        Args:
            test_cases: List of test case configurations
            mock_config: Mock connection configuration (optional)
            
        Returns:
            List of TestCaseResult objects
        """
        if self.parallel_enabled:
            return self.execute_parallel(test_cases, mock_config)
        else:
            return self.execute_sequential(test_cases, mock_config)
    
    def _print_summary(self, results: List[TestCaseResult], total_duration: float) -> None:
        """
        Print execution summary.
        
        Args:
            results: List of test results
            total_duration: Total execution time in seconds
        """
        passed = sum(1 for r in results if r.status == "PASSED")
        failed = sum(1 for r in results if r.status == "FAILED")
        errors = sum(1 for r in results if r.status == "ERROR")
        
        print("\n" + "█" * 70)
        print("📊 TEST EXECUTION SUMMARY")
        print("█" * 70)
        print(f"\n   Total Tests: {len(results)}")
        print(f"   ✅ Passed: {passed}")
        print(f"   ❌ Failed: {failed}")
        print(f"   ⚠️ Errors: {errors}")
        print(f"   ⏱️ Total Duration: {total_duration:.2f}s")
        print("\n   Results:")
        
        for result in results:
            print(f"   {result}")
        
        print("\n" + "█" * 70)
        
        if failed == 0 and errors == 0:
            print("🎉 ALL TESTS PASSED!")
        else:
            print(f"⚠️ {failed + errors} TEST(S) NEED ATTENTION")
        
        print("█" * 70 + "\n")
