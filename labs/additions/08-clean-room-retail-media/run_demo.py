"""python run_demo.py: walk through a retailer × brand clean-room collaboration."""
import json

from cleanroom.data import generate
from cleanroom.engine import CleanRoom, CleanRoomError
from cleanroom.retail_media import media_plan_summary

retailer, brand = generate()
room = CleanRoom(retailer, brand, seed=1)

print("1. Overlap (exact):", room.overlap("brand"))
print("2. Overlap by region with differential privacy (ε=1):", room.overlap_by("region", "brand", epsilon=1.0))
print("3. Closed-loop lift:", json.dumps(room.lift("brand"), indent=2))
print("4. Lift by loyalty tier:", json.dumps(room.lift("brand", by="loyalty_tier"), indent=2))
print("5. Media economics at £25k spend:", json.dumps(media_plan_summary(room.lift("brand")["all"], 25000), indent=2))
for attempt in (lambda: room._authorise("select_star", "brand", None), lambda: room.overlap_by("hem", "brand")):
    try:
        attempt()
    except CleanRoomError as e:
        print("Blocked:", e)
print(f"Audit log: {len(room.audit_log)} queries; ε spent {room.epsilon_spent}/{room.policy.epsilon_budget}")
