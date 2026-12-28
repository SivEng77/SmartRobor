# Evidence policy

The engine requests the entire eligible V3 pool. Existing physical USD profiles, emergency reserve, rent, space, working capital, exclusions and funding gates apply before ranking. Startup costs, remaining budget and break-even revenue remain simulated. Unsupported profiles return unavailable.

config/v4.json stores experimental percentages. Budget uses the share of deployable capital remaining after required costs. Preference is 100 or 0 when the user supplied choices. Competition uses the capped V3 relative share transformation. Proximity uses complementary site density and its saturation constant. The new OSM counts and registry metrics are descriptive. Reusing both V3 and V4 counts in scoring would double count overlapping evidence.

Only factors present for every eligible option enter a comparison. Divide each supported weight by their sum. Coverage is that original sum in percent. Ties favor lower total required and then category. Missing factors carry reasons. Do not compare scores across unrelated pools with different active factors. Supplier access, launch profit, demand, registry direction and experience fit lack defensible outcome evidence.

scripts/v4_business_directory/compare_recommendations.py uses 25 reference points, two simulated budgets and a cafe preference. V4 changed 5 of 50 winners relative to V3. Increasing budget weight to 30 and reducing proximity and competition to 5 each changed one more first choice relative to V4. These are sensitivity checks only.