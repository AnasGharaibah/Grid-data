import asyncio
import json
import logging
import websockets
from datetime import datetime
from typing import Dict, Any, Optional
from .schemas import PlayerState, Snapshot, StateChange
from .diffing import StateDiffer

logger = logging.getLogger(__name__)

class GRIDSubscriptionClient:
    """
    GraphQL WebSocket client for GRID Live Data Feed subscriptions.
    Replaces polling with true real-time ingestion.
    """
    def __init__(self, api_key: str, series_id: str):
        self.api_key = api_key
        self.series_id = series_id
        self.ws_url = "wss://api.grid.gg/live-data-feed/v1/graphql" # Placeholder URL
        self.differ = StateDiffer()
        self.last_snapshot: Optional[Snapshot] = None
        self.running = False

    async def connect_and_subscribe(self):
        """
        Connects to the WebSocket and subscribes to seriesState updates.
        """
        while self.running:
            try:
                async with websockets.connect(
                    self.ws_url, 
                    extra_headers={"x-api-key": self.api_key},
                    subprotocols=["graphql-ws"]
                ) as ws:
                    # GraphQL-WS protocol initialization
                    await ws.send(json.dumps({"type": "connection_init", "payload": {}}))
                    
                    # Subscribe to seriesState
                    subscribe_query = {
                        "id": "1",
                        "type": "start",
                        "payload": {
                            "query": """
                                subscription OnSeriesStateChanged($seriesId: ID!) {
                                    seriesState(seriesId: $seriesId) {
                                        gameId
                                        players {
                                            id
                                            alive
                                            position { x y }
                                            inventory
                                            hp
                                            armor
                                        }
                                    }
                                }
                            """,
                            "variables": {"seriesId": self.series_id}
                        }
                    }
                    await ws.send(json.dumps(subscribe_query))
                    
                    print(f"Subscribed to real-time updates for series {self.series_id}")
                    
                    async for message in ws:
                        data = json.loads(message)
                        if data.get("type") == "data":
                            await self.handle_payload(data["payload"]["data"]["seriesState"])
                        elif data.get("type") == "error":
                            logger.error(f"Subscription error: {data.get('payload')}")
                            
            except Exception as e:
                logger.error(f"WebSocket error: {e}. Reconnecting in 5s...")
                await asyncio.sleep(5)

    async def handle_payload(self, payload: Dict[str, Any]):
        """
        Normalizes subscription payloads into the same internal state format.
        Emits event-level updates.
        """
        players = {}
        for p in payload.get('players', []):
            pid = p['id']
            players[pid] = PlayerState(
                player_id=pid,
                alive=p['alive'],
                position={'x': p['position']['x'], 'y': p['position']['y']},
                weapon=p['inventory'][0] if p['inventory'] else "None",
                hp_bucket=self._get_bucket(p['hp']),
                armor_bucket=self._get_bucket(p['armor'])
            )
        
        new_snapshot = Snapshot(
            timestamp=datetime.now(),
            series_id=self.series_id,
            game_id=payload.get('gameId', 'game-1'),
            players=players
        )
        
        changes = self.differ.diff(self.last_snapshot, new_snapshot)
        for change in changes:
            self.emit_event(change)
            
        self.last_snapshot = new_snapshot

    def emit_event(self, change: StateChange):
        """Proof of lower latency compared to polling."""
        print(f"[REAL-TIME] {change.timestamp.strftime('%H:%M:%S.%f')[:-3]} | {change.player_id}: {change.event_type}")

    def _get_bucket(self, value: int) -> int:
        if value <= 0: return 0
        if value <= 25: return 1
        if value <= 50: return 2
        if value <= 75: return 3
        return 4

    def start(self):
        self.running = True
        asyncio.run(self.connect_and_subscribe())

    def stop(self):
        self.running = False

if __name__ == "__main__":
    client = GRIDSubscriptionClient(api_key="mock-key", series_id="live-series-123")
    # For simulation purposes in Phase 2
    # client.start()
