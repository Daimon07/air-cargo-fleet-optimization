import pandas as pd
import gurobipy as gp
from gurobipy import *

routes = pd.read_csv('routes.csv') # Cargo demand in each direction + time per flight
fleet = pd.read_csv('fleet_assumptions.csv') # Wrote this manually and contains available aircraft, cargo capacity, operating cost and usable hours per month
aircraft_routes = pd.read_csv('aircraft_routes.csv') # Allowed aircraft types per route 

D = routes['origin'].values.tolist()
A = fleet['aircraft_code'].values.tolist()
w = {}       # Cargo demand in tonnes
t = {}       # Estimated flight hours
e = {}       # A380 cargo capacity per flight
N = {}       # Available A380 aircraft
T = {}       # Monthly hours per aircraft
rate = {}    # Assumed hourly cost
C = {}
penalty_per_tonne = 10000 # USD per tonne of unmet demand (varying this actually changes the result of our model drastically -> perhaps run a sensitivity analysis??)

K = []       # Gives us allowed i, j, a combinations for the model

# Tells us the demand and flight hours for each combination of i and j
for index in range(len(routes)):
    i = routes["origin"][index]
    j = routes["destination"][index]
    w[i, j] = routes["demand_tonnes"][index]
    t[i, j] = routes["flight_hours"][index]

# Tells us the cargo capacity, available aircraft, usable hours and hourly cost for each aircraft type a
for index in range(len(fleet)):
    a = int(fleet["aircraft_code"][index])
    e[a] = fleet["cargo_tonnes_per_flight"][index]
    N[a] = fleet["available_aircraft"][index]
    T[a] = fleet["usable_hours_per_aircraft"][index]
    rate[a] = fleet["usd_per_hour"][index]    

# Tells us the allowed aircraft types for each combination of i and j, and calculates the cost per flight for each combination of i, j and a
for index in range(len(aircraft_routes)):
    i = aircraft_routes["origin"][index]
    j = aircraft_routes["destination"][index]
    a = int(aircraft_routes["aircraft_code"][index])
    K.append((i, j, a))
    C[i, j, a] = round(t[i, j] * rate[a], 3)


model = gp.Model("air_cargo :D")

x = {}
y = {}
d_sub, d_add = {}, {} # Our penalty variables for excess/shortage of demand

# Decision variables
for i, j, a in K:
    x[i, j, a] = model.addVar(vtype=GRB.INTEGER, lb=0)
    y[i, j, a] = model.addVar(vtype=GRB.CONTINUOUS, lb=0)

for i, j in w:
    d_sub[i, j] = model.addVar(vtype=GRB.CONTINUOUS, lb=0)
    d_add[i, j] = model.addVar(vtype=GRB.CONTINUOUS, lb=0)

for i, j in w:
    cargo = 0
    for a in A:
        if (i, j, a) in y:
            cargo += y[i, j, a]
    model.addConstr(cargo + d_sub[i, j] - d_add[i, j] == w[i, j])
    model.addConstr(cargo <= w[i, j])

for i, j, a in K:
    model.addConstr(y[i, j, a] <= e[a] * x[i, j, a])

for i, j, a in K:
    if i == "DXB":
        model.addConstr(x[i, j, a] == x[j, i, a])

for a in A:
    hours_used = 0

    for i, j in w:
        if (i, j, a) in x:
            hours_used += t[i, j] * x[i, j, a]
    model.addConstr(hours_used <= N[a] * T[a])

flight_cost = 0
for i, j, a in K:
    flight_cost += C[i, j, a] * x[i, j, a]
    
unmet = 0
for i, j in w:
    unmet += d_sub[i, j]

model.modelSense = GRB.MINIMIZE
model.setObjective(flight_cost + penalty_per_tonne * unmet)
model.update()
model.optimize()

if model.Status == GRB.OPTIMAL:
    print("Optimal objective (flight cost + penalty): $", round(model.ObjVal, 2))
    print("Flight cost:", round(flight_cost.getValue(), 2))
    print("Unserved cargo:", round(unmet.getValue(), 3), "tonnes")