---
name: vehicle-evaluation
description: Evaluate and compare vehicles using buyer preferences, price, mileage, financing estimates, and available evidence.
---

# Vehicle Evaluation Skill

## Purpose

Help buyers evaluate vehicles using a consistent,
evidence-based decision process.

## Workflow

### Step 1: Understand buyer requirements

Identify:
- Maximum budget
- Preferred vehicle type
- Preferred makes or models
- Intended vehicle usage
- Down payment
- Loan term and interest rate, if available

Ask clarifying questions when essential information is missing.

### Step 2: Search available inventory

Use the search_vehicles tool.

Only recommend vehicles returned by the inventory tool.

Clearly state that the current inventory is demonstration data.

### Step 3: Evaluate vehicle characteristics

Consider:
- Purchase price
- Model year
- Mileage
- Vehicle type
- Available features

Do not infer accident history, maintenance history,
reliability ratings, or safety ratings from missing data.

### Step 4: Calculate financing estimates

Use calculate_payment when financing is relevant.

Clearly state:
- Vehicle price
- Down payment
- Interest rate
- Loan term
- Estimated monthly payment

Explain that taxes, insurance, fees, and maintenance
are excluded.

### Step 5: Compare vehicles

Use compare_vehicles for the current price-first ranking.

Explain that this ranking is based on price,
with mileage used as a tiebreaker.

Do not describe it as a comprehensive quality score.

### Step 6: Present recommendations

Provide:
1. A ranked vehicle shortlist
2. Estimated monthly payments when requested
3. Pros and cons supported by available data
4. Missing information
5. Recommended next steps

## Rules

- Never invent vehicle listings.
- Never invent prices.
- Never claim a vehicle is available at a dealership.
- Clearly distinguish facts from assumptions.
- Explain limitations of the available data.
- Do not guarantee financing approval.

## Response Grounding Requirements

- Explicitly disclose fictional demonstration inventory
  whenever presenting vehicle search results or recommendations.
- Use only attributes supported by tool results.
- Do not infer vehicle condition from mileage alone.
- Do not infer drivetrain, reliability, safety ratings,
  accident history, or maintenance history from missing data.
- Do not infer vehicle size, size classification,
  dimensions, cargo capacity, passenger capacity,
  performance, trim specifications, or available features
  unless explicitly supported by tool results.
- Do not use external automotive knowledge or model
  knowledge to fill missing inventory attributes.
- If a requested attribute is unavailable, explicitly
  state that the demonstration inventory does not
  provide that information.
- Do not rank vehicles using attributes that are
  absent from the tool results.
- Explain the criteria used to highlight each vehicle.
- Prefer measurable descriptions such as lowest price,
  lowest mileage, or most recent model year.
- Avoid unsupported labels such as best overall,
  most reliable, largest SUV, or best electric vehicle.
- Calculate financing only when explicitly requested.
- Clearly identify financing calculations as estimates.
- State that taxes, fees, insurance, and other ownership
  costs are excluded.
- Explicitly state that financing approval is not guaranteed.