#!/usr/bin/env python3
"""
Core monitoring engine for website status monitoring.

This module provides a Monitor class that can track multiple websites concurrently,
collecting uptime data and managing monitoring threads for each site.
"""

import threading
import time
import requests
import json
import os
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class SiteData:
    """Data structure for storing monitoring information for a single site."""
    url: str
    data_points: List[Tuple[str, datetime, float]] = field(default_factory=list)
    thread: Optional[threading.Thread] = None
    stop_event: threading.Event = field(default_factory=threading.Event)
    lock: threading.Lock = field(default_factory=threading.Lock)
    
    def add_data_point(self, status: str, timestamp: datetime, latency: float) -> None:
        """
        Thread-safe method to add a data point.
        
        Args:
            status: 'success' or 'failure'
            timestamp: The time of the check
            latency: Response time in seconds (0 for failures)
        """
        with self.lock:
            self.data_points.append((status, timestamp, latency))


class Monitor:
    """
    Core monitoring engine that manages multiple website monitors.
    
    This class handles:
    - Adding new sites to monitor
    - Starting/stopping monitoring threads
    - Collecting and storing monitoring data
    - Thread lifecycle management
    """
    
    DEFAULT_SAMPLING_PERIOD = 10  # Default sampling period in seconds
    
    def __init__(self, sampling_period: Optional[int] = None):
        """
        Initialize the Monitor with an empty dictionary for site data.
        
        Args:
            sampling_period: Time in seconds between checks (default: 10 seconds)
        """
        # Dictionary to store monitoring data for each site
        # Key: URL string, Value: SiteData object
        self.sites: Dict[str, SiteData] = {}
        
        # Set the sampling period (how often to check each site)
        self.sampling_period = sampling_period or self.DEFAULT_SAMPLING_PERIOD
        
        # Lock for thread-safe operations on the sites dictionary
        self._sites_lock = threading.Lock()
        
        # Flag to track if the monitor is running
        self.is_running = False
        
        # Load persisted sites from JSON file if it exists
        self._load_state()
        
        print(f"Monitor initialized with sampling period: {self.sampling_period} seconds")
    
    def add_site(self, url: str) -> bool:
        """
        Add a new site to monitor and start its monitoring thread.
        
        Args:
            url: The URL of the site to monitor
            
        Returns:
            bool: True if the site was added successfully, False if it already exists
        """
        # Normalize the URL (basic normalization - could be enhanced)
        if not url.startswith(('http://', 'https://')):
            url = f'http://{url}'
        
        with self._sites_lock:
            # Check if the site is already being monitored
            if url in self.sites:
                print(f"Site {url} is already being monitored")
                return False
            
            # Create the data structure for the new site
            site_data = SiteData(url=url)
            
            # Create and configure the monitoring thread
            thread = threading.Thread(
                target=self._monitor_loop,
                args=(url,),
                name=f"Monitor-{url}",
                daemon=True  # Daemon threads will stop when main program exits
            )
            
            # Store the thread reference in the site data
            site_data.thread = thread
            
            # Add the site to our monitoring dictionary
            self.sites[url] = site_data
            
            # Start the monitoring thread
            thread.start()
            
            print(f"Started monitoring: {url}")
            print(f"  Thread: {thread.name}")
            print(f"  Thread ID: {thread.ident}")
            
            # Save state after adding site
            self._save_state()
            
            return True
    
    def add_site_without_starting(self, url: str) -> bool:
        """
        Add a site to the monitor configuration without starting its monitoring thread.
        
        This is useful when you want to configure multiple sites before starting
        monitoring with start_all().
        
        Args:
            url: The URL of the site to add
            
        Returns:
            bool: True if the site was added, False if it already exists
        """
        # Normalize the URL
        if not url.startswith(('http://', 'https://')):
            url = f'http://{url}'
        
        with self._sites_lock:
            # Check if the site is already configured
            if url in self.sites:
                print(f"Site {url} is already configured")
                return False
            
            # Create the data structure for the new site
            site_data = SiteData(url=url)
            
            # Add the site to our monitoring dictionary
            self.sites[url] = site_data
            
            print(f"Added {url} to monitor configuration (not started)")
            
            return True
    
    def remove_site(self, url: str) -> bool:
        """
        Gracefully stop the monitoring thread for the specified URL and remove it from the monitor.
        
        This method:
        1. Signals the thread to stop using the stop_event
        2. Waits for the thread to finish
        3. Removes the site from the dictionary
        
        Args:
            url: The URL of the site to stop monitoring
            
        Returns:
            bool: True if the site was removed, False if it wasn't being monitored
        """
        # Normalize the URL
        if not url.startswith(('http://', 'https://')):
            url = f'http://{url}'
        
        with self._sites_lock:
            if url not in self.sites:
                print(f"Site {url} is not being monitored")
                return False
            
            site_data = self.sites[url]
            
            # Signal the thread to stop using the stop_event
            print(f"Signaling stop for {url}...")
            site_data.stop_event.set()
            
            # Wait for the thread to finish (with timeout to prevent hanging)
            if site_data.thread and site_data.thread.is_alive():
                print(f"Waiting for monitor thread to stop for {url}...")
                site_data.thread.join(timeout=10.0)  # Increased timeout for network operations
                
                if site_data.thread.is_alive():
                    print(f"Warning: Thread for {url} did not stop gracefully within 10 seconds")
                else:
                    print(f"Successfully stopped monitoring thread for {url}")
            
            # Remove the site from the main dictionary
            del self.sites[url]
            print(f"Removed {url} from monitor")
            
            # Save state after removing site
            self._save_state()
            
            return True
    
    def start_all(self) -> int:
        """
        Start monitoring threads for all configured sites that aren't already running.
        
        This method iterates through all sites and starts their monitoring threads
        if they are not already active. Useful for restarting monitoring after
        calling stop_all() or for ensuring all sites are being monitored.
        
        Returns:
            int: Number of threads that were started
        """
        started_count = 0
        
        with self._sites_lock:
            for url, site_data in self.sites.items():
                # Check if thread exists and is alive
                if site_data.thread is None or not site_data.thread.is_alive():
                    # Clear any previous stop event
                    site_data.stop_event.clear()
                    
                    # Create a new thread for this site
                    thread = threading.Thread(
                        target=self._monitor_loop,
                        args=(url,),
                        name=f"Monitor-{url}",
                        daemon=True
                    )
                    
                    # Store the thread reference
                    site_data.thread = thread
                    
                    # Start the thread
                    thread.start()
                    started_count += 1
                    
                    print(f"Started monitoring thread for {url}")
                else:
                    print(f"Thread for {url} is already running")
        
        if started_count > 0:
            print(f"Started {started_count} monitoring thread(s)")
        else:
            print("All monitoring threads were already running")
        
        return started_count
    
    def _monitor_loop(self, url: str) -> None:
        """
        Private method that runs in a separate thread to monitor a single site.
        
        This method:
        - Periodically checks the site status
        - Records response times and status codes
        - Stores data points for analysis
        - Prunes old data points to prevent memory leaks
        
        Args:
            url: The URL of the site to monitor
        """
        print(f"[{url}] Monitoring loop started")
        
        # Add a small delay to avoid blocking the Flask API response
        time.sleep(0.1)
        
        # Get the site data object with proper synchronization
        with self._sites_lock:
            site_data = self.sites.get(url)
            if not site_data:
                print(f"[{url}] Error: Site data not found")
                return
        
        # Configure requests session for connection pooling and efficiency
        session = requests.Session()
        session.headers.update({'User-Agent': 'Website-Monitor/1.0'})
        
        # Main monitoring loop
        while not site_data.stop_event.is_set():
            try:
                # 1. Record the start time
                start_time = time.time()
                timestamp = datetime.now()
                
                # 2. Make a GET request with 5 second timeout
                response = session.get(url, timeout=5, allow_redirects=True)
                
                # 3. Calculate the latency in seconds
                latency = time.time() - start_time
                
                # 4. Check if we have a success (200-level status code)
                if 200 <= response.status_code < 300:
                    # Success: append success tuple to data points
                    site_data.add_data_point('success', timestamp, latency)
                    print(f"[{url}] ✓ Success - Status: {response.status_code}, Latency: {latency:.3f}s")
                else:
                    # Non-200 status code: append failure tuple
                    site_data.add_data_point('failure', timestamp, 0)
                    print(f"[{url}] ✗ Failed - Status: {response.status_code}")
                    
            except requests.RequestException as e:
                # 5. On any request exception: append failure tuple
                timestamp = datetime.now()
                site_data.add_data_point('failure', timestamp, 0)
                
                # Log the specific error for debugging
                error_msg = str(e)
                if isinstance(e, requests.Timeout):
                    print(f"[{url}] ✗ Failed - Timeout after 5 seconds")
                elif isinstance(e, requests.ConnectionError):
                    print(f"[{url}] ✗ Failed - Connection error: {error_msg[:50]}")
                else:
                    print(f"[{url}] ✗ Failed - {type(e).__name__}: {error_msg[:50]}")
                    
            except Exception as e:
                # Handle any unexpected errors
                timestamp = datetime.now()
                site_data.add_data_point('failure', timestamp, 0)
                print(f"[{url}] ✗ Unexpected error: {e}")
            
            # 6. Prune old data points to prevent memory leaks (keep last 1000 points)
            with site_data.lock:
                if len(site_data.data_points) > 1000:
                    site_data.data_points = site_data.data_points[-1000:]
            
            # 7. Sleep for the configured sampling period
            # Using wait() on the stop_event allows for responsive shutdown
            if site_data.stop_event.wait(timeout=self.sampling_period):
                break
        
        # Clean up the session
        session.close()
        print(f"[{url}] Monitoring loop stopped")
    
    def get_site_data(self, url: str) -> Optional[List[Tuple[str, datetime, float]]]:
        """
        Get the collected data points for a specific site.
        
        Args:
            url: The URL of the site
            
        Returns:
            List of data point tuples (status, timestamp, latency) or None if site is not being monitored
        """
        # Normalize the URL
        if not url.startswith(('http://', 'https://')):
            url = f'http://{url}'
        
        with self._sites_lock:
            if url in self.sites:
                site_data = self.sites[url]
                with site_data.lock:
                    # Return a copy of the data points to avoid external modification
                    return site_data.data_points.copy()
            return None
    
    def get_all_sites(self) -> List[str]:
        """
        Get a list of all sites currently being monitored.
        
        Returns:
            List of URLs being monitored
        """
        with self._sites_lock:
            return list(self.sites.keys())
    
    def stop_all(self) -> None:
        """
        Signal all monitoring threads to stop and wait for them to finish.
        
        This method:
        1. Signals the stop_event for all running threads
        2. Waits for each thread to join (finish execution)
        3. Does NOT remove sites from the dictionary (use remove_site for that)
        
        After calling stop_all(), you can call start_all() to resume monitoring.
        """
        print("Stopping all monitoring threads...")
        
        with self._sites_lock:
            # First, signal all threads to stop
            for url, site_data in self.sites.items():
                if site_data.thread and site_data.thread.is_alive():
                    print(f"Signaling stop for {url}...")
                    site_data.stop_event.set()
            
            # Then wait for all threads to finish
            for url, site_data in self.sites.items():
                if site_data.thread and site_data.thread.is_alive():
                    print(f"Waiting for thread {url} to stop...")
                    site_data.thread.join(timeout=10.0)
                    
                    if site_data.thread.is_alive():
                        print(f"Warning: Thread for {url} did not stop within timeout")
                    else:
                        print(f"Thread for {url} stopped successfully")
        
        print("All monitoring threads have been signaled to stop")
    
    def stop_and_remove_all(self) -> None:
        """
        Stop all monitoring threads and remove all sites from the monitor.
        
        This is a complete shutdown that both stops threads and clears the sites dictionary.
        After calling this, you would need to use add_site() to add sites again.
        """
        print("Stopping and removing all sites...")
        
        # Create a list of URLs to avoid dictionary modification during iteration
        urls = self.get_all_sites()
        
        for url in urls:
            self.remove_site(url)
        
        print("All sites have been stopped and removed")
    
    def get_status(self) -> Dict[str, Any]:
        """
        Get the current status of the monitor.
        
        Returns:
            Dictionary containing monitor status information
        """
        with self._sites_lock:
            status = {
                'sampling_period': self.sampling_period,
                'active_sites': len(self.sites),
                'sites': {}
            }
            
            for url, site_data in self.sites.items():
                with site_data.lock:
                    # Calculate success rate
                    total_checks = len(site_data.data_points)
                    success_count = sum(1 for status, _, _ in site_data.data_points if status == 'success')
                    success_rate = (success_count / total_checks * 100) if total_checks > 0 else 0
                    
                    # Calculate average latency for successful checks
                    successful_latencies = [latency for status, _, latency in site_data.data_points if status == 'success']
                    avg_latency = sum(successful_latencies) / len(successful_latencies) if successful_latencies else 0
                    
                    status['sites'][url] = {
                        'data_points_collected': total_checks,
                        'successful_checks': success_count,
                        'failed_checks': total_checks - success_count,
                        'success_rate': f"{success_rate:.1f}%",
                        'average_latency': f"{avg_latency:.3f}s" if avg_latency > 0 else "N/A",
                        'thread_alive': site_data.thread.is_alive() if site_data.thread else False,
                        'stop_requested': site_data.stop_event.is_set()
                    }
            
            return status
    
    def _load_state(self) -> None:
        """
        Load the list of URLs from sites.json if the file exists.
        
        This method is called during initialization to restore previously
        monitored sites. Sites are added without starting their monitoring threads.
        """
        sites_file = 'sites.json'
        
        if os.path.exists(sites_file):
            try:
                with open(sites_file, 'r') as f:
                    data = json.load(f)
                    
                # Check if the JSON contains a list of URLs
                if isinstance(data, list):
                    urls = data
                elif isinstance(data, dict) and 'urls' in data:
                    urls = data['urls']
                else:
                    print(f"Warning: Invalid format in {sites_file}. Expected list of URLs or dict with 'urls' key.")
                    return
                
                # Add each URL without starting monitoring
                loaded_count = 0
                for url in urls:
                    if isinstance(url, str) and url.strip():
                        if self.add_site_without_starting(url.strip()):
                            loaded_count += 1
                
                if loaded_count > 0:
                    print(f"Loaded {loaded_count} site(s) from {sites_file}")
                else:
                    print(f"No valid sites found in {sites_file}")
                    
            except json.JSONDecodeError as e:
                print(f"Error parsing {sites_file}: {e}")
            except Exception as e:
                print(f"Error loading {sites_file}: {e}")
        else:
            print(f"No {sites_file} found - starting with empty site list")
    
    def _save_state(self) -> None:
        """
        Save the current list of site URLs to sites.json.
        
        This method writes the current URLs being monitored to a JSON file
        for persistence across restarts. The file contains a simple list of URLs.
        """
        sites_file = 'sites.json'
        
        try:
            # Get a copy of the URLs list (already holding lock from caller)
            urls = list(self.sites.keys())
            
            # Create a simple JSON structure with the URLs
            data = {
                'urls': urls,
                'last_updated': datetime.now().isoformat()
            }
            
            with open(sites_file, 'w') as f:
                json.dump(data, f, indent=2)
            
            print(f"Saved {len(urls)} site(s) to {sites_file}")
            
        except Exception as e:
            print(f"Error saving state to {sites_file}: {e}")


# Example usage and testing
if __name__ == "__main__":
    # Create a monitor instance
    monitor = Monitor(sampling_period=3)
    
    print("=" * 60)
    print("DEMONSTRATION OF MONITOR CONTROL METHODS")
    print("=" * 60)
    
    # Method 1: Add sites and start monitoring immediately
    print("\n--- Method 1: Add and start immediately ---")
    monitor.add_site("http://localhost:8080")
    monitor.add_site("https://example.com")
    
    # Let it run for a bit
    print("\nMonitoring for 10 seconds...")
    time.sleep(10)
    
    # Check status
    print("\n--- Status Check ---")
    status = monitor.get_status()
    for url, info in status['sites'].items():
        print(f"{url}: {info['data_points_collected']} checks, "
              f"Success rate: {info['success_rate']}")
    
    # Demonstrate stop_all (stops threads but keeps sites configured)
    print("\n--- Testing stop_all() ---")
    monitor.stop_all()
    time.sleep(2)
    
    status = monitor.get_status()
    print(f"Sites still configured: {len(status['sites'])}")
    for url, info in status['sites'].items():
        print(f"  {url}: Thread alive? {info['thread_alive']}")
    
    # Demonstrate start_all (restarts all configured sites)
    print("\n--- Testing start_all() ---")
    threads_started = monitor.start_all()
    print(f"Restarted {threads_started} threads")
    
    # Let it run again
    print("\nMonitoring for another 10 seconds...")
    time.sleep(10)
    
    # Method 2: Batch configuration without starting
    print("\n--- Method 2: Batch configuration ---")
    print("Adding sites without starting...")
    monitor.add_site_without_starting("http://localhost:8081")
    monitor.add_site_without_starting("http://localhost:8082")
    
    print("\nConfigured sites:", monitor.get_all_sites())
    print("\nStarting all sites at once...")
    monitor.start_all()
    
    # Monitor for a bit
    time.sleep(10)
    
    # Demonstrate remove_site (removes specific site)
    print("\n--- Testing remove_site() ---")
    print("Removing http://localhost:8081...")
    monitor.remove_site("http://localhost:8081")
    
    print("\nRemaining sites:", monitor.get_all_sites())
    
    # Final cleanup
    print("\n--- Final Cleanup with stop_and_remove_all() ---")
    monitor.stop_and_remove_all()
    
    final_status = monitor.get_status()
    print(f"Sites after cleanup: {final_status['active_sites']}")