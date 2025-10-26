#!/usr/bin/env python3
"""
Test script to demonstrate the Monitor class functionality.
Run the test_server.py first on different ports with different uptime percentages.
"""

import time
from Monitor import Monitor

def main():
    # Create a monitor with 2-second sampling period for quick testing
    monitor = Monitor(sampling_period=2)
    
    print("=" * 60)
    print("Website Monitoring Test")
    print("=" * 60)
    print("\nMake sure to run test servers first:")
    print("  Terminal 1: python test_server.py 8080 0.9   # 90% uptime")
    print("  Terminal 2: python test_server.py 8081 0.5   # 50% uptime")
    print("  Terminal 3: python test_server.py 8082 0.0   # Always down")
    print("\n" + "=" * 60)
    
    # Add sites to monitor
    sites = [
        "http://localhost:8080",  # 90% uptime server
        "http://localhost:8081",  # 50% uptime server
        "http://localhost:8082",  # 0% uptime server
        "https://www.google.com",  # Real website (should be mostly up)
        "http://localhost:9999",   # Non-existent server (should always fail)
    ]
    
    print("\nAdding sites to monitor:")
    for site in sites:
        if monitor.add_site(site):
            print(f"  ✓ {site}")
        else:
            print(f"  ✗ {site} (already monitored)")
    
    print(f"\nMonitoring {len(sites)} sites with {monitor.sampling_period}s intervals...")
    print("Press Ctrl+C to stop\n")
    print("-" * 60)
    
    try:
        # Run for a while, printing status every 10 seconds
        iterations = 0
        while True:
            time.sleep(10)
            iterations += 1
            
            print(f"\n--- Status Update #{iterations} (after {iterations * 10}s) ---")
            status = monitor.get_status()
            
            for url, info in status['sites'].items():
                print(f"\n{url}:")
                print(f"  Checks: {info['data_points_collected']} total "
                      f"({info['successful_checks']} success, {info['failed_checks']} failed)")
                print(f"  Success Rate: {info['success_rate']}")
                print(f"  Avg Latency: {info['average_latency']}")
            
            print("\n" + "-" * 60)
            
    except KeyboardInterrupt:
        print("\n\nShutting down monitor...")
    
    # Show final statistics
    print("\n" + "=" * 60)
    print("FINAL STATISTICS")
    print("=" * 60)
    
    final_status = monitor.get_status()
    for url, info in final_status['sites'].items():
        print(f"\n{url}:")
        print(f"  Total Checks: {info['data_points_collected']}")
        print(f"  Success Rate: {info['success_rate']}")
        print(f"  Average Latency: {info['average_latency']}")
        
        # Get detailed data for this site
        data = monitor.get_site_data(url)
        if data and len(data) > 0:
            # Show last 3 checks
            print(f"  Last {min(3, len(data))} checks:")
            for status, timestamp, latency in data[-3:]:
                status_icon = "✓" if status == "success" else "✗"
                latency_str = f"{latency:.3f}s" if latency > 0 else "N/A"
                print(f"    {status_icon} {timestamp.strftime('%H:%M:%S')} - {status} ({latency_str})")
    
    # Clean shutdown
    print("\nStopping all monitoring threads...")
    monitor.stop_all()
    print("Monitor stopped successfully!")

if __name__ == "__main__":
    main()