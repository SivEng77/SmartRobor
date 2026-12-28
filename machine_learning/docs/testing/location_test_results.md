# Cambodia location regression results

22 December 2026 | 155 backend tests passed. Both Chrome suites passed.

Chrome submitted each reference through AI Recommendation with the medium profile and a 5,000 m radius. Each valid request returned three recommendations. Backend tests separately checked intentionally mismatched coordinates. POIs count recorded places in the radius, including those beyond the 150-marker display limit.

Market names come from the local OpenStreetMap dataset. Project references use the existing Phnom Penh and Mondul Kiri coordinates. All points passed the 2022 census boundary check.

| Code | Province | Reference | Latitude | Longitude | POIs | Valid HTTP | Mismatch HTTP |
|---:|---|---|---:|---:|---:|---:|---:|
| 1 | Banteay Meanchey | Psar Serey Sophon | 13.5870174 | 102.972497 | 178 | 200 | 422 |
| 2 | Battambang | ផ្សាណាត់ | 13.1021219 | 103.1984843 | 663 | 200 | 422 |
| 3 | Kampong Cham | Phsar Thom | 11.9906755 | 105.4647151 | 437 | 200 | 422 |
| 4 | Kampong Chhnang | ផ្សារលើ | 12.2547824 | 104.6696542 | 64 | 200 | 422 |
| 5 | Kampong Speu | Phsar Samrong | 11.8229069 | 104.7436117 | 26 | 200 | 422 |
| 6 | Kampong Thom | Kampong Thom Central Market | 12.7122453 | 104.8875241 | 101 | 200 | 422 |
| 7 | Kampot | Old Market | 10.6078772 | 104.1795875 | 544 | 200 | 422 |
| 8 | Kandal | ផ្សារតាខ្មៅ | 11.4833522 | 104.9450905 | 202 | 200 | 422 |
| 9 | Koh Kong | Phsar | 11.6083904 | 102.9815878 | 95 | 200 | 422 |
| 10 | Kratie | Phsar Kratie | 12.4848118 | 106.0181961 | 133 | 200 | 422 |
| 11 | Mondul Kiri | Project reference | 12.4558 | 107.1881 | 139 | 200 | 422 |
| 12 | Phnom Penh | Project reference | 11.5564 | 104.9282 | 5948 | 200 | 422 |
| 13 | Preah Vihear | ផ្សារកំពង់ប្រណាក | 13.8085274 | 104.9777671 | 76 | 200 | 422 |
| 14 | Prey Veng | Phsar Prey Veng | 11.4853941 | 105.3221249 | 34 | 200 | 422 |
| 15 | Pursat | Pursat Market | 12.5386693 | 103.9195594 | 70 | 200 | 422 |
| 16 | Ratanak Kiri | ផ្សារបានលុង (Phsar) | 13.7363355 | 106.9875354 | 167 | 200 | 422 |
| 17 | Siem Reap | ផ្សារចាស់ | 13.3538378 | 103.8551978 | 2600 | 200 | 422 |
| 18 | Preah Sihanouk | Phsar Leur | 10.6228181 | 103.5300224 | 502 | 200 | 422 |
| 19 | Stung Treng | ផ្សារស្ទឹងត្រែង | 13.5301357 | 105.9719035 | 142 | 200 | 422 |
| 20 | Svay Rieng | Veal Youn Market | 11.0822695 | 105.7962244 | 34 | 200 | 422 |
| 21 | Takeo | ផ្សារណាត់ | 10.9937925 | 104.7852342 | 72 | 200 | 422 |
| 22 | Oddar Meanchey | Phsar Samraong | 14.175225 | 103.5061941 | 22 | 200 | 422 |
| 23 | Kep | ផ្សារក្តាម | 10.4888554 | 104.28893 | 166 | 200 | 422 |
| 24 | Pailin | Pailin Market | 12.8597189 | 102.6034783 | 24 | 200 | 422 |
| 25 | Tboung Khmum | Suong Market | 11.9096318 | 105.6545256 | 28 | 200 | 422 |

Chrome also passed rapid switching, cross-page selection, map clicks, dragging, manual input, emulated GPS, empty coverage, reset and Khmer mobile checks.
