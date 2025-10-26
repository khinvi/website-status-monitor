#!/usr/bin/env python3
"""
Test HTTP server that simulates website uptime/downtime based on a configurable percentage.

Usage:
    python test_server.py <port> <uptime_percentage>

Examples:
    python test_server.py 8080 0.95    # 95% uptime (responds with 200 status 95% of the time)
    python test_server.py 3000 0.5     # 50% uptime (responds with 200 status 50% of the time)
    python test_server.py 8000 1.0     # 100% uptime (always responds with 200 status)
    python test_server.py 9090 0.0     # 0% uptime (always responds with 503 status)
"""

import sys
import random
from http.server import HTTPServer, BaseHTTPRequestHandler


class UptimeSimulatorHandler(BaseHTTPRequestHandler):
    """HTTP request handler that simulates server uptime based on configured percentage."""
    
    def do_GET(self):
        """
        Handle GET requests.
        
        Responds with:
        - 200 OK if random number < uptime_percentage
        - 503 Service Unavailable otherwise
        """
        # Generate a random number between 0 and 1
        random_value = random.random()
        
        # Compare with uptime percentage to determine response
        if random_value < self.server.uptime_percentage:
            # Server is "up" - send 200 OK
            self.send_response(200)
            self.send_header('Content-Type', 'text/plain')
            self.end_headers()
            response_message = f"Server is UP (random: {random_value:.3f} < uptime: {self.server.uptime_percentage})"
            self.wfile.write(response_message.encode())
            
            # Log the successful response
            print(f"✓ Sent 200 OK - {response_message}")
        else:
            # Server is "down" - send 503 Service Unavailable
            self.send_response(503)
            self.send_header('Content-Type', 'text/plain')
            self.end_headers()
            response_message = f"Server is DOWN (random: {random_value:.3f} >= uptime: {self.server.uptime_percentage})"
            self.wfile.write(response_message.encode())
            
            # Log the error response
            print(f"✗ Sent 503 Service Unavailable - {response_message}")
    
    def log_message(self, format, *args):
        """Override to suppress default HTTP server logging."""
        # We're using custom logging in do_GET, so we suppress the default logs
        pass


def main():
    """Main function to parse arguments and start the test server."""
    
    # Check command-line arguments
    if len(sys.argv) != 3:
        print("Error: Incorrect number of arguments")
        print("Usage: python test_server.py <port> <uptime_percentage>")
        print("  port: Port number to run the server on (e.g., 8080)")
        print("  uptime_percentage: Float between 0 and 1 (e.g., 0.95 for 95% uptime)")
        sys.exit(1)
    
    # Parse command-line arguments
    try:
        port = int(sys.argv[1])
        if port < 1 or port > 65535:
            raise ValueError("Port must be between 1 and 65535")
    except ValueError as e:
        print(f"Error: Invalid port number - {e}")
        sys.exit(1)
    
    try:
        uptime_percentage = float(sys.argv[2])
        if uptime_percentage < 0 or uptime_percentage > 1:
            raise ValueError("Uptime percentage must be between 0 and 1")
    except ValueError as e:
        print(f"Error: Invalid uptime percentage - {e}")
        sys.exit(1)
    
    # Create and configure the HTTP server
    server_address = ('', port)
    httpd = HTTPServer(server_address, UptimeSimulatorHandler)
    
    # Store the uptime percentage on the server instance
    # This allows the handler to access it
    httpd.uptime_percentage = uptime_percentage
    
    # Display server information
    print("=" * 50)
    print("Test Server Started")
    print("=" * 50)
    print(f"Port: {port}")
    print(f"Uptime Percentage: {uptime_percentage * 100:.1f}%")
    print(f"URL: http://localhost:{port}/")
    print("-" * 50)
    print("Press Ctrl+C to stop the server")
    print("-" * 50)
    print("\nRequest Log:")
    print("-" * 50)
    
    # Start the server
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n" + "-" * 50)
        print("Server stopped by user")
        httpd.server_close()
        sys.exit(0)


if __name__ == "__main__":
    main()