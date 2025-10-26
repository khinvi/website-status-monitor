# Website Status Monitor

A lightweight web application that monitors the uptime and performance of websites in real-time.

## Features

- Monitor multiple websites simultaneously
- Real-time uptime statistics and latency metrics
- Beautiful web dashboard with charts and graphs
- RESTful API for integration
- Automatic monitoring with configurable sampling periods
- Persistent state across restarts

## Quick Start

1. **Install dependencies** (creates virtual environment):
   ```bash
   python3 -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   pip install -r Requirements.txt
   ```

2. **Run the application**:
   ```bash
   python App.py
   ```

3. **Open your browser** and navigate to:
   ```
   http://localhost:3000
   ```

4. **Add websites to monitor**:
   - Enter a URL in the "Add New Website" field (e.g., `https://example.com`)
   - Click "Add Website" button
   - The site will start being monitored immediately

5. **Use the control buttons**:
   - **Start All Metering**: Start monitoring all configured sites
   - **Stop All Metering**: Stop monitoring (keeps sites configured)

## API Endpoints

The application provides a RESTful API:

- `GET /` - Web interface
- `GET /data` - Get monitoring data for all sites
- `GET /status` - Get monitor status
- `GET /sites` - List all monitored sites
- `POST /sites` - Add a site to monitor
- `DELETE /sites` - Remove a site from monitoring
- `GET /config` - Get configuration
- `POST /config` - Update configuration

### Example: Adding a site via API

```bash
curl -X POST http://localhost:3000/sites \
  -H "Content-Type: application/json" \
  -d '{"url": "https://example.com"}'
```

### Example: Viewing monitoring data

```bash
curl http://localhost:3000/data
```

## Configuration

The monitor runs with these default settings:

- **Sampling Period**: 10 seconds (how often each site is checked)
- **Uptime Interval**: 3600 seconds (1 hour - how far back to calculate statistics)

You can change these in the web interface or via the API.

## Troubleshooting

If the web interface shows errors or buttons don't work:

1. **Check if the server is running**:
   ```bash
   curl http://localhost:3000/status
   ```

2. **Check for hanging processes**:
   ```bash
   lsof -i:3000
   ```

3. **Restart the server**:
   ```bash
   pkill -f "python.*App.py"
   python App.py
   ```

4. **Check browser console** for any JavaScript errors (F12 → Console tab)

## Architecture

- **App.py**: Flask web server providing the API and serving the web interface
- **Monitor.py**: Core monitoring engine managing threads for each website
- **templates/Index.html**: Frontend web dashboard

## Notes

- Monitoring threads are daemon threads - they will stop when the main application exits
- State is saved to `sites.json` to persist across restarts
- Each site is monitored in a separate thread to avoid blocking
