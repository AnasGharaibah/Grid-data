import time
import logging
from datetime import datetime
from typing import Optional, Dict, Any
from .schemas import Snapshot, PlayerState
from .diffing import StateDiffer

logger = logging.getLogger(__name__)

class GRIDPoller:
    """
    Polls the GRID series-state endpoint every 250–500 ms for ONE live series.
    """
    def __init__(self, api_key: str, series_id: str, poll_interval_ms: int = 300):
        self.api_key = api_key
        self.series_id = series_id
        self.poll_interval = poll_interval_ms / 1000.0
        self.base_url = "https://api.grid.gg/central-data/v1" # Placeholder URL
        self.differ = StateDiffer()
        self.last_snapshot: Optional[Snapshot] = None
        self.running = False

    def fetch_live_series(self) -> Optional[str]:
        """
        Identify currently live VALORANT series using GRID Central Data.
        """
        # In a real scenario, we'd query /series?state=live
        # For now, we use the provided series_id or return a mock one if empty
        return self.series_id if self.series_id else "live-series-123"

    def poll_snapshot(self) -> Optional[Snapshot]:
        """
        Extract per-player state from the series-state endpoint.
        """
        try:
            # Simulated data for Phase 1 demonstration
            data = self._generate_mock_data()
            
            players = {}
            for p in data.get('players', []):
                pid = p['id']
                players[pid] = PlayerState(
                    player_id=pid,
                    alive=p['alive'],
                    position={'x': p['position']['x'], 'y': p['position']['y']},
                    weapon=p['inventory'][0] if p['inventory'] else "None",
                    hp_bucket=self._get_bucket(p['hp']),
                    armor_bucket=self._get_bucket(p['armor'])
                )
            
            return Snapshot(
                timestamp=datetime.now(),
                series_id=self.series_id,
                game_id=data.get('gameId', 'game-1'),
                players=players
            )
        except Exception as e:
            logger.error(f"Error polling snapshot: {e}")
            return None

    def _get_bucket(self, value: int) -> int:
        """Categorize HP/Armor into buckets as requested."""
        if value <= 0: return 0
        if value <= 25: return 1
        if value <= 50: return 2
        if value <= 75: return 3
        return 4

    def _generate_mock_data(self) -> Dict[str, Any]:
        """Generates mock data that changes slightly over time to test diffing."""
        # This would be replaced by actual API response processing
        import random
        
        # Static mock counter to simulate game progression
        if not hasattr(self, '_mock_counter'):
            self._mock_counter = 0
        self._mock_counter += 1
        
        # Toggle a death after a few polls
        is_player_0_alive = True
        if self._mock_counter > 3:
            is_player_0_alive = False
            
        return {
            "gameId": "game-456",
            "players": [
                {
                    "id": f"player-{i}",
                    "alive": is_player_0_alive if i == 0 else True,
                    "position": {"x": 100.0 + random.uniform(-2, 2), "y": 200.0 + random.uniform(-2, 2)},
                    "inventory": ["Ghost"] if i == 0 else ["Vandal"],
                    "hp": 100 if i != 0 or is_player_0_alive else 0,
                    "armor": 50
                } for i in range(10)
            ]
        }

    def start(self):
        self.running = True
        print(f"Starting polling for series {self.series_id} at {self.poll_interval*1000}ms interval...")
        try:
            while self.running:
                snapshot = self.poll_snapshot()
                if snapshot:
                    changes = self.differ.diff(self.last_snapshot, snapshot)
                    for change in changes:
                        print(f"[{change.timestamp.strftime('%H:%M:%S.%f')[:-3]}] {change.player_id}: {change.event_type} | {change.old_value} -> {change.new_value}")
                    
                    self.last_snapshot = snapshot
                
                time.sleep(self.poll_interval)
        except KeyboardInterrupt:
            self.stop()

    def stop(self):
        self.running = False
        print("Polling stopped.")

if __name__ == "__main__":
    poller = GRIDPoller(api_key="mock-key", series_id="live-series-123")
    poller.start()
