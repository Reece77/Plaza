# Plaza Research Dossier v1 (2006–2016)

Nov 26, 2026 · @Reece DeHaan

**Status: ACCEPTED by Reece (2026-11-26); A-tagged items still to verify.** Destined for `docs/research/dossier-v1.md`. Public macro sources only, per PL-0008: market sizes, seizure trends, policy and enforcement timelines. Every fact is tagged **S** (sourced), **D** (derived from sourced figures) or **A** (assumed, to verify or tune). No individuals are named; no operational detail is recorded.

## 1. US consumer market size, 2006–2016 (S)

Retail spending by US users, billions of 2018 dollars, best estimates (RAND, 2019):

| Year | Cocaine | Heroin | Cannabis | Methamphetamine | Total |
| --- | --- | --- | --- | --- | --- |
| 2006 | 58 | 31 | 34 | 22 | 145 |
| 2007 | 48 | 29 | 33 | 18 | 128 |
| 2008 | 39 | 31 | 37 | 15 | 122 |
| 2009 | 35 | 36 | 39 | 16 | 126 |
| 2010 | 31 | 35 | 42 | 16 | 124 |
| 2011 | 29 | 35 | 42 | 15 | 121 |
| 2012 | 27 | 37 | 42 | 17 | 123 |
| 2013 | 24 | 40 | 44 | 21 | 129 |
| 2014 | 24 | 42 | 54 | 23 | 143 |
| 2015 | 24 | 41 | 51 | 29 | 145 |
| 2016 | 24 | 43 | 52 | 27 | 146 |

Notes (S): methamphetamine estimates carry the most uncertainty; the report could not fully separate fentanyl's effect on heroin estimates; by 2016 the cannabis market was roughly the size of the cocaine and methamphetamine markets combined.

## 2. Demand indexes for v1 products (D)

Indexed to 2006 = 100 from section 1, for `markets.yaml` (national; the US Southwest share is an assumption in section 5):

| Year | Cannabis | Methamphetamine |
| --- | --- | --- |
| 2006 | 100 | 100 |
| 2008 | 109 | 68 |
| 2010 | 124 | 73 |
| 2012 | 124 | 77 |
| 2014 | 159 | 105 |
| 2016 | 153 | 123 |

**Important (D):** national cannabis spending rose, but the share supplied by imports fell after legal domestic production began (section 3). The game models the **imported** cannabis market, so its demand must fall from 2014 even as the national index rises.

**Fentanyl (D):** no market-size estimate exists for 2006–2016. Its emergence is anchored to the US death rate involving synthetic opioids other than methadone: 1.0 per 100,000 in 2013, 1.8 in 2014, 3.1 in 2015, 6.2 in 2016, an average rise of 88% a year (S, CDC). Game rule: fentanyl unlocks as a product in 2013 with demand growing about 80–90% a year to 2016 (D), with extreme heat.

## 3. Policy and enforcement timeline, 2005–2016 (S unless tagged)

| Date | Event | Game effect (D/A) |
| --- | --- | --- |
| 2005 | Mexico begins phasing in tighter limits on imports of pseudoephedrine and ephedrine | precursor scheduling risk rises (A) |
| Mar 2006 | US Combat Methamphetamine Epidemic Act signed (behind-the-counter sales, purchase limits, logbooks), fully in force by Sep 2006 | US small-scale supply squeezed; demand shifts to imported product (D) |
| Dec 2006 | Mexico's federal government launches the first major military operation against trafficking organisations, widely treated as the start of the drug war | the game's opening shock: state pressure and agency budget up (D) |
| Jan 2007 onward | Large-scale extraditions to the US begin and continue | extradition era begins: higher cost of a leader's capture (A) |
| 2007 | Mexico announces a ban on pseudoephedrine and ephedrine imports for 2008 and on their use by 2009 | substitution race event (D) |
| Oct 2007 / Jun 2008 | Mérida Initiative announced (about US$1.6bn) and signed into law | agency research and budget boost from 2008 (A) |
| 2007–2008 | Mexican methamphetamine production falls; US availability declines; US small-scale production rises to fill the gap | methamphetamine demand dips 2007–2008, as in section 2 (D) |
| Late 2008–2009 | Producers adapt with substitute chemicals and new methods; Mexican production rebounds in 2009 | substitution research pays off after about 12–18 months (A) |
| 2007–2010 | Reported drug-related deaths in Mexico: 2,477 (2007), 6,290 (2008), 7,724 (2009), 15,273 (2010) | violence index for rival aggression and fragmentation (D) |
| 2010–2011 | Organisations fragment; open conflict between former allies; violence peaks in 2011 | splinter-group rate peaks 2010–2012 (A) |
| Nov 2012 | Colorado and Washington vote to legalise recreational cannabis | first legalisation shock (D) |
| 2014 | Oregon, Alaska and the District of Columbia vote to legalise; retail sales begin in Colorado and Washington (A: verify dates) | imported cannabis demand falls (D) |
| FY2009–FY2016 | Border Patrol cannabis seizures fall by more than half, attributed to less trafficking as legal domestic production fills the market | calibration target for imported cannabis decline (D) |
| Nov 2016 | California, Nevada, Massachusetts and Maine vote to legalise | second legalisation shock (D) |
| 2013–2016 | Synthetic-opioid deaths rise sharply (section 2); 63,632 total US overdose deaths in 2016 | fentanyl era and a large rise in agency priority on synthetics (D) |

## 4. Proposed game anchors (D/A)

- **Total addressable market** in v1: the US Southwest share of the national market for the three products, roughly US$8–12bn a year in 2006 (A: from section 1 times the share in section 5).
- **The player's ceiling** by 2016: a successful organisation holds 10–20% of its corridor's supply (A, tune).
- **Cannabis:** imported demand index follows section 2 to 2013, then falls about 10–15% a year after each legalisation wave (A, calibrated to the seizure decline).
- **Methamphetamine:** follows section 2, including the 2007–2008 dip from precursor controls.
- **Fentanyl:** unlocks 2013, grows 80–90% a year, carries the highest heat.

## 5. Gaps and next research

- **US Southwest share** of national demand (A: 15–20% pending a better source).
- **Price and purity series** by product (ONDCP and DEA price and purity reports).
- **Seizure tonnage by year** at the southwest border before FY2012 (CBP's public tables start later).
- **Retail cannabis start dates** for Colorado and Washington (marked A above).
- **v2 entries** to verify: China's class-wide scheduling of fentanyl-related substances (2019), sanctions on organisations, encrypted-phone takedowns.

## 6. Heroin and cocaine, 2006–2016 (S, D, A)

Added at PL-M7c (2026-12-09, question 1 of its brief). Public macro sources only (PL-0008 §5). Every fact is tagged **S** (sourced), **D** (derived from sourced figures) or **A** (assumed, to verify or tune). No individual is named and nothing operational is recorded. "Checked" says how each S fact was confirmed on 2026-12-09.

### 6.1 US market size (S; already in section 1)

RAND's retail spending series, billions of 2018 dollars: cocaine 58, 48, 39, 35, 31, 29, 27, 24, 24, 24, 24 and heroin 31, 29, 31, 36, 35, 35, 37, 40, 42, 41, 43 for 2006–2016 (S, RAND 2019). RAND could not fully separate fentanyl's effect on the heroin estimates (S, RAND 2019). In 2006 cocaine was the largest of the four markets (S).

### 6.2 Supply geography, news level (S unless tagged)

| Fact | Tag | Source | Checked |
| --- | --- | --- | --- |
| Coca cultivation is concentrated in the Andean region: Colombia, Peru and Bolivia. | S | UNODC World Drug Report; UNODC data portal | the portal's cultivation page names the three countries |
| Global coca cultivation fell to around 2013; the 2014 area was the second smallest since the 1980s, after a 10% rise from 2013. | S (2014 statement); A (2013 as the low) | UNODC World Drug Report 2016, as reported | press summary of the report; 2013 as the low is inferred |
| Colombia's coca area rose 44% from 48,000 ha (2013) to 69,000 ha (2014), and to 96,000 ha in 2015. | S | UNODC Colombia Coca Survey 2014 and 2015 | UNODC press releases |
| About 86% of US-bound cocaine passed through the Mexico and Central America corridor in the first half of 2013, about 90% in the first half of 2015; the ONDCP put it at 91% (2008) and 93% (2009). | S | US State Department INCSR 2014 and 2016, as reported; ONDCP, Cocaine Smuggling in 2009 | press summaries; the ONDCP figures by search excerpt |
| Mexico was the origin of 93% (by weight) of heroin samples the DEA classified in 2015, and 86% in 2016. | S | DEA Heroin Signature Program reports, 2015 and 2017 | search excerpts of the reports; the PDFs were not read (A until they are) |
| US government estimates of opium poppy cultivation in Mexico: 11,000 ha (2013), 17,000 (2014), 28,000 (2015), 32,000 (2016). A UNODC and Mexican government survey, on another method and season, gives about 25,200 ha for 2015–2016. | S | ONDCP releases on Mexican poppy cultivation; UNODC press release (2018) | release table, by search excerpt |

### 6.3 The heroin-to-fentanyl shift (S, D)

Age-adjusted US death rates per 100,000 (S, CDC NCHS Data Brief 294, data table for figure 4; checked in the table itself):

| Year | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Involving heroin | 1.0 | 1.4 | 1.9 | 2.7 | 3.4 | 4.1 | 4.9 |
| Synthetic opioids other than methadone | 1.0 | 0.8 | 0.8 | 1.0 | 1.8 | 3.1 | 6.2 |

Synthetic opioids' share of the two together (D): 27% (2013), 35% (2014), 43% (2015), 56% (2016). Its rise over the 2013 level, the game's **erosion** of heroin demand (D): 0, 8%, 16% and 29%. That synthetic opioids displaced heroin in US markets from 2014 is A: the death series shows the rise, not the displacement.

### 6.4 Game indexes (D unless tagged)

| Year | 2006 | 2007 | 2008 | 2009 | 2010 | 2011 | 2012 | 2013 | 2014 | 2015 | 2016 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Cocaine (RAND, 2006 = 100) | 100 | 83 | 67 | 60 | 53 | 50 | 47 | 41 | 41 | 41 | 41 |
| Heroin, national (RAND) | 100 | 94 | 100 | 116 | 113 | 113 | 119 | 129 | 135 | 132 | 139 |
| Heroin, game (national × (1 − erosion)) | 100 | 94 | 100 | 116 | 113 | 113 | 119 | 129 | 125 | 111 | 99 |

Cocaine's game index follows RAND, not the post-2014 cultivation rise, since RAND's spending stays flat to 2016 (A). Both indexes hold their 2016 value until PL-M13.

### 6.5 Agency anchors (S, D, A)

- A new dated shock: US deaths involving heroin rise each year from 2010 (1.0 to 4.9 per 100,000 by 2016) (S, CDC Data Brief 294). Game effect: the agency's priority shifts toward heroin from 2010 (A).
- The synthetics era of 2013 (already in section 3) takes priority from cannabis, cocaine and methamphetamine, not cannabis alone (A).

### Sources for section 6

- RAND, What America's Users Spend on Illegal Drugs, 2006–2016 (2019): https://www.issup.net/files/2019-08/What%20America%27s%20Users%20Spend%20on%20Illegal%20Drugs%2C%202006%E2%80%932016.pdf
- CDC NCHS Data Brief 294 and its data table: https://www.cdc.gov/nchs/products/databriefs/db294.htm, https://www.cdc.gov/nchs/data/databriefs/db294_table.pdf
- UNODC data portal, cultivation: https://data.unodc.org/wdr2026?page=0
- UNODC, Colombia Coca Survey 2014: https://www.unodc.org/unodc/en/frontpage/2015/July/colombia-survey-2014_-unodc-study-shows-significant-increase-in-coca-leaf-production-in-high-density-areas.html
- UNODC, Colombia survey 2015: https://unodc.org/colombia/en/press/2016/Julio/informe-cultivos-de-ilicitos.html
- World Drug Report 2016, as reported: https://weforum.org/stories/2016/07/these-maps-show-how-illegal-drugs-flow-around-the-globe
- INCSR figures, as reported: https://insightcrime.org/news-analysis/central-america-still-dominant-cocaine-route-us-state-department-report
- ONDCP, Cocaine Smuggling in 2009: https://www.ojp.gov/pdffiles1/ondcp/Cocaine_Smuggling_in_2009.pdf
- DEA, The 2015 Heroin Signature Report: https://www.dea.gov/sites/default/files/2018-07/DEA-DCW-DIR-032-17%20The%202015%20Heroin%20Signature%20Report.pdf
- DEA, 2017 Heroin Signature Program: https://dea.gov/documents/2020/2020-08/2020-08-11/2017-heroin-signature-program-publication
- ONDCP, Mexican poppy cultivation estimates: https://trumpwhitehouse.archives.gov/briefings-statements/new-annual-data-released-white-house-office-national-drug-control-policy-shows-poppy-cultivation-potential-heroin-production-remain-record-high-levels-mexico
- UNODC, Mexico's second opium poppy survey (2018): https://www.unodc.org/unodc/en/press/releases/2018/November/mexico-and-unodc-present-second-opium-poppy-cultivation-survey.html

## Sources

- RAND, What America's Users Spend on Illegal Drugs, 2006–2016 (2019): [PDF](https://www.issup.net/files/2019-08/What%20America%27s%20Users%20Spend%20on%20Illegal%20Drugs%2C%202006%E2%80%932016.pdf)
- US Department of Justice, NDIC methamphetamine assessment (2010): [justice.gov](https://www.justice.gov/archive/ndic/pubs38/38661/meth.htm)
- Combat Methamphetamine Epidemic Act of 2005: [Wikipedia](https://en.wikipedia.org/wiki/Combat_Methamphetamine_Epidemic_Act_of_2005)
- Timeline of the Mexican drug war: [Wikipedia](https://en.wikipedia.org/wiki/Timeline_of_the_Mexican_drug_war)
- Timeline of cannabis laws in the United States: [Wikipedia](https://en.wikipedia.org/wiki/Timeline_of_cannabis_laws_in_the_United_States)
- Texas Tribune on Border Patrol cannabis seizures (2016): [texastribune.org](https://www.texastribune.org/2016/12/09/marijuana-legalization-texas)
- CDC NCHS Data Brief 294, Drug Overdose Deaths 1999–2016: [cdc.gov](https://cdc.gov/nchs/products/databriefs/db294.htm)
- CDC MMWR, Drug and Opioid-Involved Overdose Deaths 2013–2017: [cdc.gov](https://www.cdc.gov/mmwr/volumes/67/wr/mm675152e1.htm)

## Ideas to expand

- Replace the Wikipedia-sourced violence figures with official Mexican statistics (INEGI homicide data) before pinning.
- Add a v2 section on producing-region and transit-country trends from UNODC's World Drug Reports.
