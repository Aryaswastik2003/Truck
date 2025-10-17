# truck_optimize_fn.py
from typing import List, Dict
from poc_truck import Box, TruckPacker

def truck_optimize(total_boxes: List[Dict], Truck: Dict):
    """
    total_boxes: [{"type": str, "length": float, "width": float, "height": float, "weight": float, "quantity": int, "cost": float}, ...]
    Truck: {"name": str, "dims": [L, W, H], "payload": float, "emission_factor": float}
    
    Returns a list with one dict containing optimization results
    """

    all_boxes = []
    box_id = 0

    # Generate Box objects from total_boxes
    for box in total_boxes:
        quantity = box.get("quantity", 1)
        for _ in range(quantity):
            all_boxes.append(Box(
                type=box["type"],
                length=box["length"],
                width=box["width"],
                height=box["height"],
                weight=box["weight"],
                id=box_id
            ))
            box_id += 1

    # Initialize the TruckPacker
    packer = TruckPacker(
        truck_length=Truck["dims"][0],
        truck_width=Truck["dims"][1],
        truck_height=Truck["dims"][2],
        max_weight=Truck["payload"]
    )

    # Pack the boxes
    placements, unpacked = packer.pack_boxes(all_boxes)

    # Compute volume & weight utilization
    truck_volume = Truck["dims"][0] * Truck["dims"][1] * Truck["dims"][2]
    used_volume = sum(p.length * p.height * p.width for p in placements)
    total_weight = sum(p.box.weight for p in placements)

    volume_util_pct = round((used_volume / truck_volume) * 100, 2) if truck_volume > 0 else 0
    weight_util_pct = round((total_weight / Truck["payload"]) * 100, 2) if Truck["payload"] > 0 else 0

    # Cost & CO2
    total_cost = sum(box.get("cost", 0) * box.get("quantity", 1) for box in total_boxes)
    cost_per_box = total_cost / len(placements) if placements else 0
    co2_emissions_tCO2e = total_cost * Truck.get("emission_factor", 1)

    # Orientation / plotting details
    orientation_details = [
        {"type": p.box.type, "coords": [p.x, p.y, p.z], "dims": [p.length, p.height, p.width], "rotation_idx": p.rotation_idx}
        for p in placements
    ]

    # Estimate total trips (assuming truck is fully loaded each trip)
    total_trips = 1
    if len(placements) < len(all_boxes):
        total_trips = (len(all_boxes) + len(placements) - 1) // len(placements)

    return [{
        "total_no_of_box_in_container": len(placements),
        "total_volume_utilization": volume_util_pct,
        "total_weight_utilization": weight_util_pct,
        "cost_per_box": cost_per_box,
        "cost_per_shipment": total_cost,
        "co2_emissions_tCO2e": co2_emissions_tCO2e,
        "orentation_details": orientation_details,
        "total_trips": total_trips
    }]
