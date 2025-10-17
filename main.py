# main.py
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Dict
from pydantic import BaseModel
from datetime import datetime
from truck_optimize_fn import truck_optimize

# =====================================================
# Setup FastAPI
# =====================================================
app = FastAPI(title="Real-World 3D Truck Optimization API")

# CORS setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# =====================================================
# Static Data: Trucks, Boxes, Cities
# =====================================================
BOX_CATALOG = {
    "Crate 400x300x120": {"dims": [400, 300, 120], "weight": 15},
    "Crate 400x300x235": {"dims": [400, 300, 235], "weight": 15},
    "PP Box": {"dims": [1900, 1200, 800], "weight": 15},
    "FLC 1200x1000x595": {"dims": [1200, 1000, 595], "weight": 800},
    "PLS 1200x800x450": {"dims": [1200, 800, 450], "weight": 450},
}

TRUCKS = {
    "TATA_ACE": {
        "name": "TATA ACE",
        "fuel": "Petrol",
        "weight_capacity_ton": 5,
        "dims": [2500, 1500, 1500],
        "emission_factor": 2.3,
        "mileage": 12,
        "price": [
            {
                "source": "Delhi",
                "destination": "Kanpur",
                "distance": 480,
                "price": 2000,
                "price_history": {"20250201": 2000, "20250301": 3000},
            },
            {
                "source": "Dehradun",
                "destination": "Lucknow",
                "distance": 550,
                "price": 2500,
                "price_history": {"20250201": 2500, "20250301": 2700},
            },
        ],
    },
    "22FT": {
        "name": "22 ft Truck",
        "fuel": "Diesel",
        "weight_capacity_ton": 7.5,
        "dims": [6700, 2440, 2440],
        "emission_factor": 2.3,
        "mileage": 8,
        "price": [
            {
                "source": "Delhi",
                "destination": "Mumbai",
                "distance": 1450,
                "price": 22000,
                "price_history": {"20250201": 21000, "20250301": 22000},
            }
        ],
    },
}

CITIES = ["Mumbai", "Delhi", "Bangalore", "Kolkata", "Chennai", "Hyderabad", "Kanpur", "Lucknow", "Dehradun"]

# =====================================================
# Utility Functions
# =====================================================
def find_price_for_route(truck_data: dict, source: str, destination: str) -> Dict:
    """Finds the price info for a given source-destination pair for the truck"""
    for route in truck_data.get("price", []):
        if route["source"].lower() == source.lower() and route["destination"].lower() == destination.lower():
            return route
    return None


def shipment_emission(price: float, ef_value: float) -> float:
    """Calculates CO₂ emissions for a shipment"""
    return round(price * ef_value, 3)


# =====================================================
# Pydantic Models
# =====================================================
class BoxRequest(BaseModel):
    box_type: str
    quantity: int = 1


class OptimizeRequest(BaseModel):
    truck_key: str
    boxes: List[BoxRequest]
    source_city: str
    destination_city: str




# =====================================================
# API Endpoints
# =====================================================
@app.get("/")
async def root():
    return {
        "name": "3D Truck Optimization API",
        "version": "2.0",
        "endpoints": {
            "optimize": "/api/optimize",
            "health": "/api/health",
        },
    }


@app.get("/api/health")
async def health_check():
    return {"status": "healthy"}


# Define fixed box costs
BOX_COSTS = {
    "PLS": 14722.19,
    "FLC": 30947.19,
    "Crate": 771.96
}

@app.post("/api/optimize")
async def optimize(request: OptimizeRequest):
    # Validate truck
    truck_data = TRUCKS.get(request.truck_key)
    if not truck_data:
        raise HTTPException(status_code=400, detail=f"Invalid truck key: {request.truck_key}")

    # Validate route
    route_info = find_price_for_route(truck_data, request.source_city, request.destination_city)
    if not route_info:
        raise HTTPException(status_code=404, detail=f"No route found for {request.source_city} -> {request.destination_city}")

    # Prepare total_boxes input with fixed costs
    total_boxes = []
    for b in request.boxes:
        box_info = BOX_CATALOG.get(b.box_type)
        if not box_info:
            raise HTTPException(status_code=400, detail=f"Invalid box type: {b.box_type}")

        main_type = b.box_type.split()[0]  # e.g., "PLS", "FLC", "Crate"
        cost = BOX_COSTS.get(main_type, 0)

        total_boxes.append({
            "type": b.box_type,
            "length": box_info["dims"][0],
            "width": box_info["dims"][1],
            "height": box_info["dims"][2],
            "weight": box_info["weight"],
            "quantity": b.quantity,
            "cost": cost,
        })

    # Prepare truck input for POC function
    truck = {
        "name": truck_data["name"],
        "dims": truck_data["dims"],
        "payload": truck_data["weight_capacity_ton"] * 1000,  # convert ton -> kg
        "emission_factor": truck_data["emission_factor"],
    }

    # Call POC function
    optimization_result = truck_optimize(total_boxes, truck)

    # Shipment details
    price = route_info["price"]
    distance = route_info["distance"]
    co2 = shipment_emission(price, truck["emission_factor"])

    # Update optimization result with route & cost info
    optimization_result[0].update({
        "truck_name": truck_data["name"],
        "source_city": request.source_city,
        "destination_city": request.destination_city,
        "distance_km": distance,
        "base_price": price,
        "final_price": round(price + optimization_result[0]["cost_per_shipment"], 2),
        "co2_emission_tCO2e": co2,
        "price_history": route_info["price_history"],
    })

    return optimization_result


# =====================================================
# Run Locally
# =====================================================
if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting Real-World Truck Optimization API at http://localhost:8000")
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
