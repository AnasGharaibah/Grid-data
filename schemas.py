from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from datetime import datetime

@dataclass
class PlayerState:
    player_id: str
    alive: bool
    position: Dict[str, float]  # {'x': 0.0, 'y': 0.0}
    weapon: str
    hp_bucket: int
    armor_bucket: int

@dataclass
class Snapshot:
    timestamp: datetime
    series_id: str
    game_id: str
    players: Dict[str, PlayerState]

@dataclass
class StateChange:
    player_id: str
    event_type: str  # PLAYER_DIED, WEAPON_CHANGED, POSITION_UPDATED, HP_CHANGED
    old_value: Any
    new_value: Any
    timestamp: datetime
