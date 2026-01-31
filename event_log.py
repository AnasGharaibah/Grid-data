from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Any, Optional
from .schemas import StateChange, Snapshot

@dataclass
class TacticalEvent:
    timestamp: datetime
    series_id: str
    game_id: str
    player_id: str
    event_type: str
    metadata: Dict[str, Any]

class TacticalEventLogger:
    """
    Transforms raw live updates into coach-usable tactical events.
    Aggregates low-level events into higher-level signals.
    """
    def __init__(self):
        self.event_log: List[TacticalEvent] = []
        self.deaths_this_round: List[str] = []
        self.current_game_id: Optional[str] = None

    def process_change(self, change: StateChange, current_snapshot: Snapshot) -> List[TacticalEvent]:
        tactical_events = []
        
        # Reset deaths if game/round changes (simplified for this task)
        if self.current_game_id != current_snapshot.game_id:
            self.deaths_this_round = []
            self.current_game_id = current_snapshot.game_id

        # Low-level event to Tactical event mapping
        metadata = {
            "position": current_snapshot.players[change.player_id].position,
            "weapon": current_snapshot.players[change.player_id].weapon,
            "hp_bucket": current_snapshot.players[change.player_id].hp_bucket
        }

        # Higher-level signal: "First death"
        if change.event_type == "PLAYER_DIED":
            if not self.deaths_this_round:
                tactical_events.append(TacticalEvent(
                    timestamp=change.timestamp,
                    series_id=current_snapshot.series_id,
                    game_id=current_snapshot.game_id,
                    player_id=change.player_id,
                    event_type="FIRST_DEATH",
                    metadata={**metadata, "signal": "Opening death of the round"}
                ))
            
            # Higher-level signal: "Death without trade window"
            # (Simplified: if no enemy died within 2s, but here we only track current player death)
            # In a real system, we'd check against other players' deaths in the last few seconds.
            tactical_events.append(TacticalEvent(
                timestamp=change.timestamp,
                series_id=current_snapshot.series_id,
                game_id=current_snapshot.game_id,
                player_id=change.player_id,
                event_type="PLAYER_KILLED",
                metadata=metadata
            ))
            self.deaths_this_round.append(change.player_id)

        # Higher-level signal: "Weapon disadvantage fight"
        if change.event_type == "HP_CHANGED" and change.new_value < change.old_value:
            # If player is taking damage while having a weaker weapon (simulated logic)
            if metadata["weapon"] in ["Classic", "Shorty", "Ghost"]:
                tactical_events.append(TacticalEvent(
                    timestamp=change.timestamp,
                    series_id=current_snapshot.series_id,
                    game_id=current_snapshot.game_id,
                    player_id=change.player_id,
                    event_type="WEAPON_DISADVANTAGE_ENGAGEMENT",
                    metadata={**metadata, "warning": "Player engaged with secondary weapon"}
                ))

        self.event_log.extend(tactical_events)
        return tactical_events

    def get_latest_events(self, count=5) -> List[TacticalEvent]:
        """Returns the most recent tactical events."""
        return self.event_log[-count:] if self.event_log else []

    def get_tactical_conclusions(self) -> List[str]:
        """Example tactical conclusions derived from live data."""
        conclusions = []
        if self.deaths_this_round:
            first_death = next((e for e in self.event_log if e.event_type == "FIRST_DEATH"), None)
            if first_death:
                conclusions.append(f"Tactical Note: Player {first_death.player_id} was the first to die at {first_death.metadata['position']}. Consider adjusting opening pathing.")
        
        disadvantage_fights = [e for e in self.event_log if e.event_type == "WEAPON_DISADVANTAGE_ENGAGEMENT"]
        if disadvantage_fights:
            conclusions.append(f"Economic Note: {len(disadvantage_fights)} engagements occurred while players were on eco weapons. Win probability significantly reduced.")
            
        return conclusions
