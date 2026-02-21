


import asyncio
import hashlib
import json
import logging
import random
import signal
import sys
import argparse
import unittest
from datetime import datetime, timedelta
from typing import Dict, Optional, Set, Callable, Any, List
from dataclasses import dataclass, asdict
from unittest.mock import Mock, AsyncMock, patch

try:
    import httpx
    from bs4 import BeautifulSoup
except ImportError:
    print("Installing required packages...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "httpx>=0.27.0", "beautifulsoup4>=4.12.0", "lxml>=4.9.0"])
    import httpx
    from bs4 import BeautifulSoup


logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class StatusEvent:
    """Represents a status update event"""
    product: str
    status: str
    timestamp: datetime
    event_id: Optional[str] = None
    details: Optional[str] = None
    
    def __hash__(self):
        return hash((self.product, self.status, self.timestamp.isoformat()))
    
    def __eq__(self, other):
        if not isinstance(other, StatusEvent):
            return False
        return (self.product == other.product and 
                self.status == other.status and 
                self.timestamp == other.timestamp)

class BaseStatusTracker:
    """Base class for status page trackers"""
    
    def __init__(self, check_interval: int = 60):
        self.check_interval = check_interval
        self.seen_events: Set[StatusEvent] = set()
        self.callbacks: list[Callable[[StatusEvent], None]] = []
        self.running = False
        self.last_content_hash: Optional[str] = None
        
    def register_callback(self, callback: Callable[[StatusEvent], None]):
        """Register a callback function for new events"""
        self.callbacks.append(callback)
        
    def _notify_callbacks(self, event: StatusEvent):
        """Notify all registered callbacks about a new event"""
        for callback in self.callbacks:
            try:
                callback(event)
            except Exception as e:
                logger.error(f"Callback error: {e}")
                
    def _compute_content_hash(self, content: str) -> str:
        """Compute hash of content to detect changes"""
        return hashlib.md5(content.encode()).hexdigest()
    
    async def start(self):
        """Start the tracker"""
        self.running = True
        await self._run()
        
    async def stop(self):
        """Stop the tracker"""
        self.running = False
        
    async def _run(self):
        """Main tracking loop - to be implemented by subclasses"""
        raise NotImplementedError

class OpenAITracker(BaseStatusTracker):
    """OpenAI specific status tracker with intelligent polling"""
    
    STATUS_PAGE_URL = "https://status.openai.com"
    API_ENDPOINTS = [
        "/api/v2/incidents.json",
        "/api/v2/status.json",
        "/api/v2/scheduled-maintenances.json"
    ]
    
    def __init__(self, check_interval: int = 30, use_api: bool = True):
        super().__init__(check_interval)
        self.use_api = use_api
        self.client = httpx.AsyncClient(
            timeout=30.0,
            follow_redirects=True,
            headers={
                'User-Agent': 'Mozilla/5.0 (compatible; StatusTracker/1.0)'
            }
        )
        self.polling_attempts = 0
        
    async def __aenter__(self):
        return self
        
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
        
    def _extract_events_from_html(self, html_content: str) -> list[StatusEvent]:
        """Extract status events from HTML content"""
        events = []
        try:
            soup = BeautifulSoup(html_content, 'lxml')
            
           
            incidents = soup.find_all(['div', 'article'], class_=lambda x: x and 
                                     any(term in str(x).lower() for term in 
                                         ['incident', 'update', 'status', 'event']))
            
            if not incidents:
               
                incidents = soup.find_all(['div', 'section'], class_=lambda x: x and 
                                         'incident' in str(x).lower())
            
            for incident in incidents:
                try:
                    
                    product_elem = incident.find(['h2', 'h3', 'h4', 'p'], 
                                                class_=lambda x: x and ('title' in str(x).lower() or 'name' in str(x).lower()))
                    product = product_elem.get_text(strip=True) if product_elem else "OpenAI API"
                    
                    
                    status_elem = incident.find(['p', 'div'], 
                                               class_=lambda x: x and ('message' in str(x).lower() or 'description' in str(x).lower() or 'body' in str(x).lower()))
                    status = status_elem.get_text(strip=True) if status_elem else "Status update"
                    
                   
                    time_elem = incident.find('time')
                    timestamp = datetime.now()
                    if time_elem and time_elem.get('datetime'):
                        try:
                            timestamp = datetime.fromisoformat(time_elem['datetime'].replace('Z', '+00:00'))
                        except:
                            pass
                    
                    event = StatusEvent(
                        product=product[:200],
                        status=status[:500],
                        timestamp=timestamp,
                        details=incident.get_text(strip=True)[:1000]
                    )
                    
                    if event not in events:
                        events.append(event)
                        
                except Exception as e:
                    logger.debug(f"Error parsing incident: {e}")
                    continue
                    
        except Exception as e:
            logger.error(f"Error parsing HTML: {e}")
            
        return events if events else []
        
    async def _fetch_via_api(self) -> Optional[list[StatusEvent]]:
        """Attempt to fetch status via API endpoints"""
        events = []
        
        for endpoint in self.API_ENDPOINTS:
            try:
                url = f"{self.STATUS_PAGE_URL}{endpoint}"
                response = await self.client.get(url)
                
                if response.status_code == 200:
                    data = response.json()
                    
                    # Parse incident data
                    if 'incidents' in data:
                        for incident in data['incidents']:
                            if not incident.get('incident_updates'):
                                continue
                                
                            for update in incident['incident_updates']:
                                event = StatusEvent(
                                    product=incident.get('name', 'OpenAI API')[:200],
                                    status=update.get('body', 'No details')[:500],
                                    timestamp=datetime.fromisoformat(
                                        update.get('created_at', datetime.now().isoformat()).replace('Z', '+00:00')
                                    ),
                                    event_id=update.get('id'),
                                    details=json.dumps(incident)[:1000]
                                )
                                events.append(event)
                        return events
                    
            except Exception as e:
                logger.debug(f"API fetch failed for {endpoint}: {e}")
                continue
                
        return None
        
    async def _check_for_updates(self):
        """Check for status updates"""
        new_events = []
        
    
        if self.use_api:
            api_events = await self._fetch_via_api()
            if api_events:
                new_events = api_events
                
      
        if not new_events:
            try:
                response = await self.client.get(self.STATUS_PAGE_URL)
                if response.status_code == 200:
                    content_hash = self._compute_content_hash(response.text)
                    
            
                    if self.last_content_hash != content_hash:
                        self.last_content_hash = content_hash
                        new_events = self._extract_events_from_html(response.text)
                        
            except Exception as e:
                logger.error(f"Failed to fetch status page: {e}")
                return
                
        
        for event in new_events:
            if event not in self.seen_events:
                self.seen_events.add(event)
                self._notify_callbacks(event)
                
    async def _run(self):
        """Main tracking loop with adaptive polling"""
        consecutive_failures = 0
        
        while self.running:
            try:
                await self._check_for_updates()
                consecutive_failures = 0
                
            except Exception as e:
                consecutive_failures += 1
                logger.error(f"Update check failed: {e}")
                
           
            interval = self.check_interval
            if consecutive_failures > 3:
                interval = min(interval * 2, 300)  
                
           
            for _ in range(int(interval)):
                if not self.running:
                    break
                await asyncio.sleep(1)

class SimulatedOpenAITracker(OpenAITracker):
    """Simulated version for demonstration purposes"""
    
    def __init__(self, check_interval: int = 10):
        super().__init__(check_interval)
        self.simulation_events = [
            StatusEvent(
                product="Chat Completions API",
                status="Degraded performance due to upstream issue",
                timestamp=datetime.now() - timedelta(minutes=5)
            ),
            StatusEvent(
                product="Responses API",
                status="Minor outage in US-East region",
                timestamp=datetime.now() - timedelta(minutes=2)
            ),
            StatusEvent(
                product="Assistants API",
                status="Increased latency detected",
                timestamp=datetime.now()
            ),
        ]
        self.event_index = 0
        
    async def _check_for_updates(self):
        """Simulate receiving updates"""
        if self.event_index < len(self.simulation_events):
            event = self.simulation_events[self.event_index]
            self.event_index += 1
            
            if event not in self.seen_events:
                self.seen_events.add(event)
                self._notify_callbacks(event)
                await asyncio.sleep(2)  # Simulate time between events
        else:
            # Simulate random new events occasionally
            if random.random() < 0.2:  # 20% chance of new event
                products = ["Chat Completions", "Responses", "Assistants", "Images", "Audio", "Fine-tuning"]
                statuses = [
                    "Operational", "Degraded performance", "Partial outage",
                    "Under maintenance", "Investigating", "Resolved"
                ]
                
                event = StatusEvent(
                    product=f"OpenAI API - {random.choice(products)}",
                    status=random.choice(statuses),
                    timestamp=datetime.now()
                )
                
                if event not in self.seen_events:
                    self.seen_events.add(event)
                    self._notify_callbacks(event)

class StatusTrackerManager:
    """Manages multiple status page trackers efficiently"""
    
    def __init__(self):
        self.trackers: Dict[str, BaseStatusTracker] = {}
        self.running = False
        self.tasks = []
        
    def add_tracker(self, name: str, tracker: BaseStatusTracker):
        """Add a tracker to manage"""
        self.trackers[name] = tracker
        
    def _create_console_callback(self, tracker_name: str):
        """Create a callback function for console output"""
        def callback(event: StatusEvent):
            timestamp = event.timestamp.strftime('%Y-%m-%d %H:%M:%S')
            print(f"\n[{timestamp}]  {tracker_name}")
            print(f" Product: {event.product}")
            print(f" Status: {event.status}")
            if event.details:
                print(f" Details: {event.details[:200]}...")
            print("-" * 80)
            
        return callback
        
    async def start(self):
        """Start all trackers"""
        self.running = True
        
        for name, tracker in self.trackers.items():
            tracker.register_callback(self._create_console_callback(name))
            task = asyncio.create_task(tracker.start())
            self.tasks.append(task)
            
        await asyncio.gather(*self.tasks, return_exceptions=True)
        
    async def stop(self):
        """Stop all trackers"""
        self.running = False
        for tracker in self.trackers.values():
            await tracker.stop()
            
        for task in self.tasks:
            task.cancel()

def signal_handler():
    """Handle shutdown signals"""
    print("\n\nShutting down tracker...")
    sys.exit(0)

async def run_real_tracker(args):
    """Run the real OpenAI tracker"""
    manager = StatusTrackerManager()
    
    async with OpenAITracker(check_interval=args.interval, use_api=not args.no_api) as tracker:
        manager.add_tracker("OpenAI Status", tracker)
        
        print("🚀 Starting OpenAI Status Tracker (Real Mode)")
        print(f"⏱️  Polling interval: {args.interval} seconds")
        print("🔍 Press Ctrl+C to stop\n")
        
        for sig in (signal.SIGTERM, signal.SIGINT):
            signal.signal(sig, lambda s, f: signal_handler())
        
        try:
            await manager.start()
        except KeyboardInterrupt:
            await manager.stop()
            print("\n Tracker stopped")

async def run_simulated_tracker():
    """Run the simulated tracker demo"""
    print(" Running Simulated OpenAI Status Tracker Demo")
    print("This shows how the tracker would behave with real data\n")
    
    tracker = SimulatedOpenAITracker(check_interval=5)
    
    def console_callback(event):
        timestamp = event.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        print(f"\n[{timestamp}]  Product: {event.product}")
        print(f"Status: {event.status}")
        print("-" * 60)
    
    tracker.register_callback(console_callback)
    
    print("Starting tracker simulation (will run for 30 seconds)...")
    print("-" * 60)
    
    run_task = asyncio.create_task(tracker.start())
    await asyncio.sleep(30)
    await tracker.stop()
    run_task.cancel()
    
    print("\n Demo complete!")

def run_tests():
    """Run unit tests"""
    print("🧪 Running unit tests...\n")
    
   
    class SimpleTests(unittest.TestCase):
        def test_event_creation(self):
            now = datetime.now()
            event = StatusEvent("Test", "Status", now)
            self.assertEqual(event.product, "Test")
            self.assertEqual(event.status, "Status")
            
        def test_event_hashing(self):
            now = datetime.now()
            event1 = StatusEvent("Test", "Status", now)
            event2 = StatusEvent("Test", "Status", now)
            event3 = StatusEvent("Diff", "Status", now)
            self.assertEqual(hash(event1), hash(event2))
            self.assertNotEqual(hash(event1), hash(event3))
            
        def test_content_hash(self):
            tracker = OpenAITracker()
            content = "test content"
            hash1 = tracker._compute_content_hash(content)
            hash2 = tracker._compute_content_hash(content)
            self.assertEqual(hash1, hash2)
    
    suite = unittest.TestLoader().loadTestsFromTestCase(SimpleTests)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    
    return result.wasSuccessful()

def main():
    """Main entry point"""
    parser = argparse.ArgumentParser(description="OpenAI Status Page Tracker")
    parser.add_argument("--interval", type=int, default=30,
                       help="Polling interval in seconds (default: 30)")
    parser.add_argument("--no-api", action="store_true",
                       help="Disable API-based fetching, use HTML parsing only")
    parser.add_argument("--debug", action="store_true",
                       help="Enable debug logging")
    parser.add_argument("--simulate", action="store_true",
                       help="Run in simulation mode with fake data")
    parser.add_argument("--test", action="store_true",
                       help="Run unit tests")
    
    args = parser.parse_args()
    
    if args.debug:
        logging.getLogger().setLevel(logging.DEBUG)
    
    if args.test:
        success = run_tests()
        sys.exit(0 if success else 1)
    elif args.simulate:
        asyncio.run(run_simulated_tracker())
    else:
        asyncio.run(run_real_tracker(args))

if __name__ == "__main__":
    main()