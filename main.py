#!/usr/bin/env python3
"""
Python Test Automation Framework
Main entry point for executing test cases against the mock load balancer API.

This framework demonstrates:
- Configuration-driven automation (YAML)
- Parallel test execution (ThreadPoolExecutor)
- Modular test structure with 4-stage workflow
- Mock SSH/RDP connection handlers
"""

import argparse
import logging
import sys
import os

# Add src to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.config_parser import ConfigParser, setup_logging
from src.test_executor import TestExecutor


def parse_arguments() -> argparse.Namespace:
    """
    Parse command line arguments.
    
    Returns:
        Parsed arguments namespace
    """
    parser = argparse.ArgumentParser(
        description="Python Test Automation Framework for Mock Load Balancer API",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                    # Run all enabled test cases
  python main.py --sequential       # Run tests sequentially
  python main.py --config custom    # Use custom config directory
  python main.py --test-case 0      # Run only the first test case
        """
    )
    
    parser.add_argument(
        "--config",
        default="config",
        help="Path to configuration directory (default: config)"
    )
    
    parser.add_argument(
        "--sequential",
        action="store_true",
        help="Run tests sequentially instead of in parallel"
    )
    
    parser.add_argument(
        "--test-case",
        type=int,
        default=None,
        help="Run only a specific test case by index (0-based)"
    )
    
    parser.add_argument(
        "--skip-mock-connections",
        action="store_true",
        help="Skip mock connection tests"
    )
    
    parser.add_argument(
        "--verbose",
        "-v",
        action="store_true",
        help="Enable verbose logging"
    )
    
    return parser.parse_args()


def print_banner() -> None:
    """Print the framework banner."""
    banner = """
╔══════════════════════════════════════════════════════════════════════════════╗
║                                                                              ║
║     ██████╗ ██╗   ██╗████████╗██╗  ██╗ ██████╗ ███╗   ██╗                   ║
║     ██╔══██╗╚██╗ ██╔╝╚══██╔══╝██║  ██║██╔═══██╗████╗  ██║                   ║
║     ██████╔╝ ╚████╔╝    ██║   ███████║██║   ██║██╔██╗ ██║                   ║
║     ██╔═══╝   ╚██╔╝     ██║   ██╔══██║██║   ██║██║╚██╗██║                   ║
║     ██║        ██║      ██║   ██║  ██║╚██████╔╝██║ ╚████║                   ║
║     ╚═╝        ╚═╝      ╚═╝   ╚═╝  ╚═╝ ╚═════╝ ╚═╝  ╚═══╝                   ║
║                                                                              ║
║              TEST AUTOMATION FRAMEWORK v1.0.0                                ║
║              Mock Load Balancer API Testing                                  ║
║                                                                              ║
╚══════════════════════════════════════════════════════════════════════════════╝
    """
    print(banner)


def main() -> int:
    """
    Main entry point for the test automation framework.
    
    Returns:
        Exit code (0 for success, 1 for failure)
    """
    # Print banner
    print_banner()
    
    # Parse arguments
    args = parse_arguments()
    
    # Initialize configuration parser
    config_parser = ConfigParser(config_dir=args.config)
    
    try:
        # Load configurations
        print("\n📁 Loading Configurations...")
        config = config_parser.load_config()
        test_cases_config = config_parser.load_test_cases()
        
        # Setup logging
        logging_config = config_parser.get_logging_config()
        if args.verbose:
            logging_config['level'] = 'DEBUG'
        setup_logging(logging_config)
        
        print("   ✓ Configuration loaded successfully")
        
        # Validate configuration
        print("\n🔍 Validating Configuration...")
        if not config_parser.validate_config():
            print("   ❌ Configuration validation failed")
            return 1
        print("   ✓ Configuration valid")
        
        # Get enabled test cases
        test_cases = config_parser.get_enabled_test_cases()
        
        # Filter to specific test case if requested
        if args.test_case is not None:
            if args.test_case < 0 or args.test_case >= len(test_cases):
                print(f"\n❌ Invalid test case index: {args.test_case}")
                print(f"   Available indices: 0 to {len(test_cases) - 1}")
                return 1
            test_cases = [test_cases[args.test_case]]
            print(f"\n📌 Running single test case: {test_cases[0].get('name')}")
        
        if not test_cases:
            print("\n⚠️ No enabled test cases found")
            return 0
        
        print(f"\n📋 Found {len(test_cases)} enabled test case(s):")
        for i, tc in enumerate(test_cases):
            print(f"   {i}. {tc.get('name')}")
        
        # Get mock connection configuration
        mock_config = None if args.skip_mock_connections else config_parser.get_mock_connection_config()
        
        # Initialize test executor
        api_config = config_parser.get_api_config()
        auth_config = config_parser.get_auth_config()
        execution_config = config_parser.get_execution_config()
        
        # Override parallel setting if --sequential flag is set
        if args.sequential:
            execution_config['parallel_enabled'] = False
        
        executor = TestExecutor(api_config, auth_config, execution_config)
        
        # Execute tests
        print("\n" + "=" * 70)
        print("🚀 STARTING TEST EXECUTION")
        print("=" * 70)
        
        results = executor.execute(test_cases, mock_config)
        
        # Calculate final status
        passed = sum(1 for r in results if r.status == "PASSED")
        total = len(results)
        
        if passed == total:
            print("\n🎉 All tests passed successfully!")
            return 0
        else:
            print(f"\n⚠️ {total - passed} of {total} tests failed")
            return 1
            
    except FileNotFoundError as e:
        print(f"\n❌ Configuration Error: {e}")
        print("   Please ensure config files exist in the config directory")
        return 1
        
    except Exception as e:
        print(f"\n❌ Unexpected Error: {e}")
        logging.exception("Unexpected error during execution")
        return 1


if __name__ == "__main__":
    sys.exit(main())
