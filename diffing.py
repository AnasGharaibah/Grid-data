from typing import List, Optional
from .schemas import Snapshot, StateChange, PlayerState
import math

class StateDiffer:
    """
    Implements state diffing between consecutive snapshots to detect:
    - Player death (alive -> false)
    - Weapon change
    - Significant position movement
    - HP bucket change
    """
    def __init__(self, movement_threshold: float = 5.0):
        self.movement_threshold = movement_threshold

    def diff(self, old_snapshot: Optional[Snapshot], new_snapshot: Snapshot) -> List[StateChange]:
        if not old_snapshot:
            return []

        changes = []
        for player_id, new_state in new_snapshot.players.items():
            if player_id not in old_snapshot.players:
                continue
            
            old_state = old_snapshot.players[player_id]

            # Player death (alive -> false)
            if old_state.alive and not new_state.alive:
                changes.append(StateChange(
                    player_id=player_id,
                    event_type="PLAYER_DIED",
                    old_value=True,
                    new_value=False,
                    timestamp=new_snapshot.timestamp
                ))

            # Weapon change
            if old_state.weapon != new_state.weapon:
                changes.append(StateChange(
                    player_id=player_id,
                    event_type="WEAPON_CHANGED",
                    old_value=old_state.weapon,
                    new_value=new_state.weapon,
                    timestamp=new_snapshot.timestamp
                ))

            # HP bucket change
            if old_state.hp_bucket != new_state.hp_bucket:
                changes.append(StateChange(
                    player_id=player_id,
                    event_type="HP_CHANGED",
                    old_value=old_state.hp_bucket,
                    new_value=new_state.hp_bucket,
                    timestamp=new_snapshot.timestamp
                ))

            # Significant position movement
            dist = math.sqrt(
                (new_state.position['x'] - old_state.position['x'])**2 +
                (new_state.position['y'] - old_state.position['y'])**2
            )
            if dist > self.movement_threshold:
                changes.append(StateChange(
                    player_id=player_id,
                    event_type="POSITION_UPDATED",
                    old_value=old_state.position,
                    new_value=new_state.position,
                    timestamp=new_snapshot.timestamp
                ))

        return changes
