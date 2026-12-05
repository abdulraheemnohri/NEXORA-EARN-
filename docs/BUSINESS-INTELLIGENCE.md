# Business Intelligence & Research Engine

This module is a local research notebook and decision-support calculator. It does not scrape websites, query paid data services, or claim to measure total market demand.

## Workflow
1. Create an opportunity with a customer, problem, proposed solution and pricing hypothesis.
2. Score five dimensions from 1–5: demand (25%), pain severity (25%), differentiation (15%), feasibility (20%), and monetization (15%).
3. Attach evidence records with source type, observation, optional URL and confidence rating.
4. Record competitor offers, visible pricing, strengths, gaps and source URLs.
5. Add customer feedback using a 1–5 rating and a segment label.
6. Run the profitability scenario with selling price, unit cost, fixed costs and expected monthly units.
7. Export the opportunity register as CSV.

## Score interpretation
Weighted score = (demand×25 + pain×25 + differentiation×15 + feasibility×20 + monetization×15) ÷ 5. This is a prioritization heuristic, not a probability of success or measured market size. Scores are human-entered assumptions; evidence count and customer ratings are displayed separately.

## Profitability model
Contribution per unit = selling price − variable unit cost.
Gross margin = contribution ÷ selling price × 100.
Break-even units = ceiling(fixed costs ÷ contribution), when contribution is positive.
Estimated profit = (selling price − unit cost) × expected units − fixed costs.

Taxes, payment fees, refunds, inventory risk, currency conversion and other omitted costs are excluded. Use the same currency for all inputs. This is a scenario calculator, not accounting or tax advice.

## Evidence discipline
Only record observations actually found. Add dates and source links where possible. Competitor data can become stale; verify prices and features before acting. The app does not fetch or validate source pages automatically. Never enter private customer details, passwords or payment credentials.
