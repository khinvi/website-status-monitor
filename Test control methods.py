#!/usr/bin/env python3
"""
Comprehensive test script demonstrating all Monitor control methods.
Shows how to start, stop, add, and remove sites dynamically.
"""

import time
from Monitor import Monitor

def print_separator(title):
    """Helper function to print formatted section separators."""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)

def print_status_summary(monitor):
    """Helper function to print a summary of the monitor status."""
    status = monitor.get_status()
    print(f"\nActive sites: {status['active_sites']}")
    for url, info in status['sites'].items():
        alive = "✓ Running" if info['thread_alive'] else "✗ Stopped"
        print(f"  {url}: {alive} - {info['data_points_collected']} checks, {info['success_rate']} success")

def main():
    # Initialize the monitor
    monitor = Monitor(sampling_period=2)
    
    print_separator("MONITOR CONTROL METHODS DEMONSTRATION")
    
    print("\nThis demo requires test servers running on:")
    print("  - localhost:8080 (use: python test_server.py 8080 0.9)")
    print("  - localhost:8081 (use: python test_server.py 8081 0.5)")
    print("\nPress Enter to continue...")
    input()
    
    # ========== TEST 1: Basic add_site with automatic start ==========
    print_separator("TEST 1: add_site() - Add and auto-start")
    
    print("Adding sites with automatic start...")
    monitor.add_site("http://localhost:8080")
    monitor.add_site("http://localhost:8081")
    monitor.add_site("https://www.google.com")
    
    print_status_summary(monitor)
    print("\nMonitoring for 6 seconds...")
    time.sleep(6)
    print_status_summary(monitor)
    
    # ========== TEST 2: stop_all() - Stop threads but keep configuration ==========
    print_separator("TEST 2: stop_all() - Stop threads, keep config")
    
    print("Calling stop_all()...")
    monitor.stop_all()
    
    print("\nAfter stop_all():")
    print_status_summary(monitor)
    print("\nNote: Sites are still configured but threads are stopped")
    
    # ========== TEST 3: start_all() - Restart all configured sites ==========
    print_separator("TEST 3: start_all() - Restart all sites")
    
    print("Calling start_all()...")
    threads_started = monitor.start_all()
    print(f"Result: {threads_started} threads started")
    
    print_status_summary(monitor)
    print("\nMonitoring for 6 seconds...")
    time.sleep(6)
    print_status_summary(monitor)
    
    # ========== TEST 4: remove_site() - Remove specific site ==========
    print_separator("TEST 4: remove_site() - Remove specific site")
    
    print("Removing https://www.google.com...")
    removed = monitor.remove_site("https://www.google.com")
    print(f"Removal successful: {removed}")
    
    print_status_summary(monitor)
    
    # ========== TEST 5: add_site_without_starting() - Batch configuration ==========
    print_separator("TEST 5: Batch configuration without auto-start")
    
    # First stop everything
    print("Stopping all current monitoring...")
    monitor.stop_all()
    
    print("\nAdding multiple sites without starting...")
    monitor.add_site_without_starting("http://localhost:8082")
    monitor.add_site_without_starting("http://localhost:9999")  # Non-existent
    monitor.add_site_without_starting("https://httpbin.org/delay/1")
    
    print("\nSites configured but not started:")
    print_status_summary(monitor)
    
    print("\nNow starting all sites at once...")
    threads_started = monitor.start_all()
    print(f"Started {threads_started} threads")
    
    print("\nMonitoring for 8 seconds...")
    time.sleep(8)
    print_status_summary(monitor)
    
    # ========== TEST 6: Dynamic add/remove during monitoring ==========
    print_separator("TEST 6: Dynamic add/remove while monitoring")
    
    print("Current sites:", monitor.get_all_sites())
    
    print("\nAdding a new site while others are running...")
    monitor.add_site("https://httpbin.org/status/200")
    
    print("\nRemoving a site while others continue...")
    monitor.remove_site("http://localhost:9999")
    
    print_status_summary(monitor)
    
    # ========== TEST 7: Thread resilience - start_all() with mixed states ==========
    print_separator("TEST 7: start_all() with mixed thread states")
    
    print("Stopping just one site's thread...")
    sites = monitor.get_all_sites()
    if sites:
        site_to_stop = sites[0]
        with monitor._sites_lock:
            monitor.sites[site_to_stop].stop_event.set()
        
        time.sleep(3)  # Wait for thread to stop
        
        print(f"\nStopped thread for {site_to_stop}")
        print_status_summary(monitor)
        
        print("\nCalling start_all() to restart any stopped threads...")
        restarted = monitor.start_all()
        print(f"Restarted {restarted} thread(s)")
        print_status_summary(monitor)
    
    # ========== TEST 8: stop_and_remove_all() - Complete cleanup ==========
    print_separator("TEST 8: stop_and_remove_all() - Complete cleanup")
    
    print("Before cleanup:")
    print_status_summary(monitor)
    
    print("\nCalling stop_and_remove_all()...")
    monitor.stop_and_remove_all()
    
    print("\nAfter cleanup:")
    print_status_summary(monitor)
    
    # ========== TEST 9: Verify we can start fresh after cleanup ==========
    print_separator("TEST 9: Starting fresh after cleanup")
    
    print("Adding new sites after complete cleanup...")
    monitor.add_site("http://localhost:8080")
    monitor.add_site("http://localhost:8081")
    
    print_status_summary(monitor)
    
    print("\nMonitoring for 4 seconds...")
    time.sleep(4)
    print_status_summary(monitor)
    
    # ========== Final cleanup ==========
    print_separator("DEMO COMPLETE - Final Cleanup")
    
    print("Stopping and removing all sites...")
    monitor.stop_and_remove_all()
    
    print("\nFinal state:")
    print_status_summary(monitor)
    print("\nDemo completed successfully!")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nDemo interrupted by user")
        print("Cleaning up...")
        # Could add cleanup code here if needed