#!/usr/bin/env python3
"""
Flask API for Website Status Monitor.

This API provides endpoints for:
- Managing monitored sites (add/remove)
- Retrieving monitoring data
- Configuring monitor settings
- Serving the web interface
"""

from flask import Flask, jsonify, request, render_template, send_from_directory
from flask_cors import CORS
from datetime import datetime, timedelta
import os
import json
from typing import Dict, List, Tuple, Any
from Monitor import Monitor

# Initialize Flask app
app = Flask(__name__, 
            static_folder='static',
            template_folder='templates')

# Enable CORS for API access
CORS(app)

# Configuration variables - can be overridden by environment variables
config = {
    'sampling_period': int(os.getenv('SAMPLING_PERIOD', 10)),  # seconds between checks
    'uptime_interval': int(os.getenv('UPTIME_INTERVAL', 3600))  # seconds to calculate uptime over (default: 1 hour)
}

# Initialize the Monitor instance with config
monitor = Monitor(sampling_period=config['sampling_period'])

# =============================================================================
# Helper Functions
# =============================================================================

def prune_data_by_interval(data_points: List[Tuple[str, datetime, float]], 
                          interval_seconds: int) -> List[Dict[str, Any]]:
    """
    Prune data points to only include those within the specified interval.
    
    Args:
        data_points: List of tuples (status, timestamp, latency)
        interval_seconds: Number of seconds to look back
        
    Returns:
        List of dictionaries with pruned data
    """
    if not data_points:
        return []
    
    current_time = datetime.now()
    cutoff_time = current_time - timedelta(seconds=interval_seconds)
    
    # Filter and convert data points
    pruned_data = []
    for status, timestamp, latency in data_points:
        if timestamp >= cutoff_time:
            pruned_data.append({
                'status': status,
                'timestamp': timestamp.isoformat(),
                'latency': round(latency, 3) if latency > 0 else 0,
                'timestamp_unix': timestamp.timestamp()
            })
    
    return pruned_data

def calculate_uptime_percentage(data_points: List[Tuple[str, datetime, float]], 
                               interval_seconds: int) -> float:
    """
    Calculate uptime percentage for the given interval.
    
    Args:
        data_points: List of tuples (status, timestamp, latency)
        interval_seconds: Number of seconds to calculate uptime over
        
    Returns:
        Uptime percentage (0-100)
    """
    if not data_points:
        return 0.0
    
    current_time = datetime.now()
    cutoff_time = current_time - timedelta(seconds=interval_seconds)
    
    # Count successes and failures within the interval
    successes = 0
    total = 0
    
    for status, timestamp, _ in data_points:
        if timestamp >= cutoff_time:
            total += 1
            if status == 'success':
                successes += 1
    
    if total == 0:
        return 0.0
    
    return round((successes / total) * 100, 2)

def get_average_latency(data_points: List[Tuple[str, datetime, float]], 
                        interval_seconds: int) -> float:
    """
    Calculate average latency for successful requests in the given interval.
    
    Args:
        data_points: List of tuples (status, timestamp, latency)
        interval_seconds: Number of seconds to calculate average over
        
    Returns:
        Average latency in seconds
    """
    if not data_points:
        return 0.0
    
    current_time = datetime.now()
    cutoff_time = current_time - timedelta(seconds=interval_seconds)
    
    latencies = []
    for status, timestamp, latency in data_points:
        if timestamp >= cutoff_time and status == 'success' and latency > 0:
            latencies.append(latency)
    
    if not latencies:
        return 0.0
    
    return round(sum(latencies) / len(latencies), 3)

# =============================================================================
# Web Interface Routes
# =============================================================================

@app.route('/')
def index():
    """
    Root route that serves the main HTML file.
    For now, returns a JSON response. Will be updated to serve HTML template.
    """
    # Check if we have an Index.html template
    template_path = os.path.join(app.template_folder or 'templates', 'Index.html')
    if os.path.exists(template_path):
        return render_template('Index.html')
    else:
        # Return API information if no template exists
        return jsonify({
            'application': 'Website Status Monitor API',
            'version': '1.0',
            'status': 'running',
            'endpoints': {
                'GET /': 'This page',
                'GET /data': 'Get all monitored site data',
                'GET /status': 'Get monitor status',
                'POST /sites': 'Add a site to monitor',
                'DELETE /sites': 'Remove a site from monitoring',
                'POST /config': 'Update configuration',
                'GET /config': 'Get current configuration'
            }
        })

@app.route('/static/<path:filename>')
def serve_static(filename):
    """Serve static files (CSS, JS, etc.)"""
    return send_from_directory('static', filename)

# =============================================================================
# Data Retrieval Endpoints
# =============================================================================

@app.route('/data', methods=['GET'])
def get_data():
    """
    GET endpoint that returns all monitored site data.
    Data is pruned to only include points from the last uptime_interval.
    
    Returns:
        JSON object with site data and statistics
    """
    try:
        # Get all monitored sites
        sites = monitor.get_all_sites()
        
        # Build response data
        response_data = {
            'timestamp': datetime.now().isoformat(),
            'uptime_interval': config['uptime_interval'],
            'sites': {}
        }
        
        for url in sites:
            # Get raw data points
            data_points = monitor.get_site_data(url)
            
            if data_points is not None:
                # Prune data to uptime interval
                pruned_data = prune_data_by_interval(data_points, config['uptime_interval'])
                
                # Calculate statistics
                uptime_percentage = calculate_uptime_percentage(data_points, config['uptime_interval'])
                avg_latency = get_average_latency(data_points, config['uptime_interval'])
                
                # Get latest status
                latest_status = 'unknown'
                latest_timestamp = None
                if data_points:
                    latest_status = data_points[-1][0]
                    latest_timestamp = data_points[-1][1].isoformat()
                
                response_data['sites'][url] = {
                    'url': url,
                    'data_points': pruned_data,
                    'statistics': {
                        'uptime_percentage': uptime_percentage,
                        'average_latency': avg_latency,
                        'total_checks': len(pruned_data),
                        'successful_checks': sum(1 for dp in pruned_data if dp['status'] == 'success'),
                        'failed_checks': sum(1 for dp in pruned_data if dp['status'] == 'failure')
                    },
                    'latest': {
                        'status': latest_status,
                        'timestamp': latest_timestamp
                    }
                }
        
        return jsonify(response_data), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/status', methods=['GET'])
def get_status():
    """
    Get the current status of the monitor.
    
    Returns:
        JSON object with monitor status
    """
    try:
        status = monitor.get_status()
        status['config'] = config
        return jsonify(status), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# =============================================================================
# Site Management Endpoints
# =============================================================================

@app.route('/sites', methods=['POST'])
def add_site():
    """
    POST endpoint to add a site to monitor.
    
    Expected JSON body: {'url': 'http://example.com'}
    
    Returns:
        JSON response with success/error status
    """
    try:
        # Get JSON data from request
        data = request.get_json()
        
        if not data or 'url' not in data:
            return jsonify({
                'error': 'Missing required field: url',
                'expected': {'url': 'http://example.com'}
            }), 400
        
        url = data['url'].strip()
        
        # Validate URL format
        if not url:
            return jsonify({'error': 'URL cannot be empty'}), 400
        
        # Basic URL validation
        if not (url.startswith('http://') or url.startswith('https://')):
            return jsonify({'error': 'URL must start with http:// or https://'}), 400
        
        # Check URL length
        if len(url) > 2048:
            return jsonify({'error': 'URL is too long (max 2048 characters)'}), 400
        
        # Add the site to monitor
        success = monitor.add_site(url)
        
        if success:
            return jsonify({
                'success': True,
                'message': f'Successfully added {url} to monitoring',
                'url': url
            }), 201
        else:
            return jsonify({
                'success': False,
                'message': f'Site {url} is already being monitored',
                'url': url
            }), 409
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/sites', methods=['DELETE'])
def remove_site():
    """
    DELETE endpoint to remove a site from monitoring.
    
    Expected JSON body: {'url': 'http://example.com'}
    
    Returns:
        JSON response with success/error status
    """
    try:
        # Get JSON data from request
        data = request.get_json()
        
        if not data or 'url' not in data:
            return jsonify({
                'error': 'Missing required field: url',
                'expected': {'url': 'http://example.com'}
            }), 400
        
        url = data['url']
        
        # Remove the site from monitor
        success = monitor.remove_site(url)
        
        if success:
            return jsonify({
                'success': True,
                'message': f'Successfully removed {url} from monitoring',
                'url': url
            }), 200
        else:
            return jsonify({
                'success': False,
                'message': f'Site {url} is not being monitored',
                'url': url
            }), 404
            
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/sites', methods=['GET'])
def list_sites():
    """
    GET endpoint to list all monitored sites.
    
    Returns:
        JSON array of monitored URLs
    """
    try:
        sites = monitor.get_all_sites()
        return jsonify({
            'sites': sites,
            'count': len(sites)
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# =============================================================================
# Configuration Endpoints
# =============================================================================

@app.route('/config', methods=['POST'])
def update_config():
    """
    POST endpoint to update configuration.
    
    Expected JSON body: {
        'sampling_period': 10,  # optional, in seconds
        'uptime_interval': 3600  # optional, in seconds
    }
    
    Returns:
        JSON response with updated configuration
    """
    try:
        # Get JSON data from request
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No configuration data provided'}), 400
        
        # Update sampling period if provided
        if 'sampling_period' in data:
            sampling_period = data['sampling_period']
            
            # Validate sampling period
            if not isinstance(sampling_period, (int, float)) or sampling_period <= 0:
                return jsonify({
                    'error': 'Invalid sampling_period. Must be a positive number'
                }), 400
            
            # Update the monitor's sampling period
            monitor.sampling_period = sampling_period
            config['sampling_period'] = sampling_period
            
            # Restart monitoring threads with new sampling period
            monitor.stop_all()
            monitor.start_all()
        
        # Update uptime interval if provided
        if 'uptime_interval' in data:
            uptime_interval = data['uptime_interval']
            
            # Validate uptime interval
            if not isinstance(uptime_interval, (int, float)) or uptime_interval <= 0:
                return jsonify({
                    'error': 'Invalid uptime_interval. Must be a positive number'
                }), 400
            
            config['uptime_interval'] = uptime_interval
        
        return jsonify({
            'success': True,
            'message': 'Configuration updated successfully',
            'config': config
        }), 200
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/config', methods=['GET'])
def get_config():
    """
    GET endpoint to retrieve current configuration.
    
    Returns:
        JSON object with current configuration
    """
    try:
        return jsonify(config), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# =============================================================================
# Control Endpoints
# =============================================================================

@app.route('/control/start', methods=['POST'])
def start_monitoring():
    """Start all configured monitoring threads."""
    try:
        started = monitor.start_all()
        return jsonify({
            'success': True,
            'message': f'Started {started} monitoring threads'
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/control/stop', methods=['POST'])
def stop_monitoring():
    """Stop all monitoring threads (keeps configuration)."""
    try:
        monitor.stop_all()
        return jsonify({
            'success': True,
            'message': 'All monitoring threads stopped'
        }), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# =============================================================================
# Error Handlers
# =============================================================================

@app.errorhandler(404)
def not_found(error):
    """Handle 404 errors."""
    return jsonify({'error': 'Endpoint not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    """Handle 500 errors."""
    return jsonify({'error': 'Internal server error'}), 500

# =============================================================================
# Main Execution
# =============================================================================

if __name__ == '__main__':
    print("=" * 60)
    print("Website Status Monitor API")
    print("=" * 60)
    print(f"Sampling Period: {config['sampling_period']} seconds")
    print(f"Uptime Interval: {config['uptime_interval']} seconds")
    print("\nAPI Endpoints:")
    print("  GET    /         - Main interface")
    print("  GET    /data     - Get all site data")
    print("  GET    /status   - Get monitor status")
    print("  GET    /sites    - List all sites")
    print("  POST   /sites    - Add a site")
    print("  DELETE /sites    - Remove a site")
    print("  GET    /config   - Get configuration")
    print("  POST   /config   - Update configuration")
    print("  POST   /control/start - Start monitoring")
    print("  POST   /control/stop  - Stop monitoring")
    print("=" * 60)
    
    # Run the Flask app with reduced file usage
    app.run(debug=False, host='0.0.0.0', port=3000, threaded=True)