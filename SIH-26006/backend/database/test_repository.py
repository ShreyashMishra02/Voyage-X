from database.repository import get_data


data = get_data()

print("\n✅ Supabase repository loaded successfully!\n")

print("freight_history:", len(data.freight))
print("market_data:    ", len(data.market))
print("routes:         ", len(data.routes))
print("cargo_types:    ", len(data.cargo_types))
print("ports:          ", len(data.ports))
print("vessels:        ", len(data.vessels))
print("operations:     ", len(data.operations))
print("weather_risk:   ", len(data.weather))

print("\n--- Ports ---")
print(data.ports.head())

print("\n--- Vessels ---")
print(data.vessels.head())

print("\n--- Weather ---")
print(data.weather.head())
