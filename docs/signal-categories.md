# Signal Categories

## Overview

CI-MAS uses 24 predefined signal categories to classify competitive intelligence. Each category is assigned a default priority level (RED, YELLOW, or GREEN) based on its strategic impact to thyssenkrupp Automotive's aftermarket business.

The ScoreAgent uses these categories during automated classification. Admins can override the category and priority of any signal.

---

## Priority Distribution

| Priority | Count | Meaning |
|---|---|---|
| **RED** | 14 categories | High strategic impact. Immediate attention. Email alert triggered. |
| **YELLOW** | 7 categories | Moderate impact. Monitor closely. Included in weekly report. |
| **GREEN** | 3 categories | Informational. Low immediate impact. Included in weekly report. |

---

## RED Categories (14)

### 1. M_AND_A
- **Name:** Mergers & Acquisitions
- **Priority:** RED
- **Description:** Competitor acquisitions, mergers, takeover bids, or acquisition targets. Includes both completed deals and confirmed negotiations.
- **Example Signals:**
  - "ZF acquires SuspensionTech GmbH for EUR 45M to strengthen digital aftermarket portfolio"
  - "Tenneco in advanced talks to acquire regional distributor in Southeast Asia"
  - "KYB completes merger with Japanese shock absorber manufacturer"

### 2. STOCK_STATUS
- **Name:** Stock Market & Financial Status
- **Priority:** RED
- **Description:** IPO activity, delisting, stock price crashes, credit rating changes, bankruptcy filings, or significant financial distress signals.
- **Example Signals:**
  - "Tenneco shares drop 25% after Q3 earnings miss"
  - "KW Automotive exploring IPO on Frankfurt Stock Exchange"
  - "KONI parent company credit rating downgraded to BB-"

### 3. RESTRUCTURING
- **Name:** Corporate Restructuring
- **Priority:** RED
- **Description:** Major organizational changes, division spin-offs, workforce reductions, operational restructuring programs.
- **Example Signals:**
  - "ZF announces restructuring of aftermarket division, 500 jobs affected"
  - "Tenneco to split into two independent companies"
  - "FOX Factory restructures European operations, closes UK office"

### 4. FACTORY_CONSTRUCTION
- **Name:** Factory Construction & Expansion
- **Priority:** RED
- **Description:** New factory construction, major plant expansions, relocation of manufacturing capacity.
- **Example Signals:**
  - "KYB breaks ground on new shock absorber plant in Mexico"
  - "ZF investing EUR 200M in new aftermarket warehouse in Poland"
  - "Tenneco expands Monroe production facility in Belgium by 30%"

### 5. TECH_TRENDS
- **Name:** Technology Trends
- **Priority:** RED
- **Description:** Emerging technology adoption, R&D breakthroughs, patent filings, technology strategy shifts relevant to aftermarket.
- **Example Signals:**
  - "ZF develops AI-powered predictive maintenance for aftermarket suspension"
  - "KYB patents new adaptive damping technology for electric vehicles"
  - "Tenneco invests in 3D-printed replacement parts technology"

### 6. REGIONAL_STRATEGIES
- **Name:** Regional Market Strategies
- **Priority:** RED
- **Description:** Market entry/exit in specific regions, regional expansion plans, geographic strategy shifts.
- **Example Signals:**
  - "KYB announces major expansion into Indian aftermarket"
  - "FOX Factory exits European distributor network, focuses on Americas"
  - "ZF launches dedicated ASEAN aftermarket hub in Singapore"

### 7. INVESTOR_INFLUENCE
- **Name:** Investor Influence & Activism
- **Priority:** RED
- **Description:** Activist investor campaigns, private equity involvement, significant shareholder changes, investor-driven strategic shifts.
- **Example Signals:**
  - "Activist investor pushes Tenneco to spin off aftermarket division"
  - "Private equity firm acquires 15% stake in KONI"
  - "KW Automotive receives EUR 100M growth investment from PE fund"

### 8. JOINT_VENTURES
- **Name:** Joint Ventures
- **Priority:** RED
- **Description:** Formation or dissolution of joint ventures, strategic alliances with shared equity or governance.
- **Example Signals:**
  - "ZF and Chinese OEM form joint venture for aftermarket EV components"
  - "Tenneco and Bosch create JV for connected suspension diagnostics"
  - "KYB-Hitachi JV dissolved, KYB takes full control of operations"

### 9. TECH_PARTNERSHIPS
- **Name:** Technology Partnerships
- **Priority:** RED
- **Description:** Non-equity technology collaborations, co-development agreements, licensing deals, platform partnerships.
- **Example Signals:**
  - "FOX Factory partners with Tesla on aftermarket suspension calibration"
  - "ZF collaborates with Microsoft on AI-driven parts forecasting"
  - "KONI partners with motorsport team for technology transfer to aftermarket"

### 10. COMPANY_VISION
- **Name:** Company Vision & Strategy
- **Priority:** RED
- **Description:** Public statements about long-term strategy, vision changes, strategic roadmap announcements, CEO communications.
- **Example Signals:**
  - "ZF CEO announces 'Aftermarket 2030' strategy focusing on electrification"
  - "Tenneco shifts vision from pure replacement parts to predictive maintenance"
  - "KYB publishes 5-year plan prioritizing Asian market dominance"

### 11. DIVESTITURES
- **Name:** Sales & Divestitures
- **Priority:** RED
- **Description:** Sale of business units, product lines, or regional operations. Asset disposal.
- **Example Signals:**
  - "Tenneco sells non-core exhaust aftermarket division for USD 300M"
  - "ZF divests legacy hydraulic steering aftermarket business"
  - "FOX Factory sells European MTB component line to focus on automotive"

### 12. MARKET_SEGMENTATION
- **Name:** Market Segmentation
- **Priority:** RED
- **Description:** Changes in target market segments, new segment entry, segment abandonment, market positioning shifts.
- **Example Signals:**
  - "KYB enters premium aftermarket segment with new product line"
  - "Tenneco repositions Monroe as value brand, launches premium sub-brand"
  - "ZF targets fleet management aftermarket with dedicated business unit"

### 13. SPECIFIC_INNOVATIONS
- **Name:** Specific Product Innovations
- **Priority:** RED
- **Description:** Launch of novel products, breakthrough features, unique selling propositions in the aftermarket.
- **Example Signals:**
  - "ZF launches world's first self-adjusting aftermarket shock absorber"
  - "KONI introduces smartphone-controllable adjustable dampers for aftermarket"
  - "KYB develops first fully recyclable shock absorber for European market"

### 14. WAREHOUSE_LOGISTICS
- **Name:** Warehouse & Logistics
- **Priority:** RED
- **Description:** New distribution centers, logistics partnerships, supply chain restructuring, inventory strategy changes.
- **Example Signals:**
  - "Tenneco opens automated distribution center in Netherlands"
  - "ZF partners with Amazon for aftermarket parts fulfillment in North America"
  - "KYB restructures Asian supply chain, consolidates from 8 to 3 regional hubs"

---

## YELLOW Categories (7)

### 15. REVENUE_GROWTH
- **Name:** Revenue & Growth
- **Priority:** YELLOW
- **Description:** Quarterly/annual revenue figures, growth rates, market share data, sales volume trends for aftermarket business.
- **Example Signals:**
  - "ZF aftermarket division reports 8% YoY revenue growth in Q4 2025"
  - "Tenneco Monroe brand achieves record sales in North American aftermarket"
  - "KYB reports 12% decline in European aftermarket revenue"

### 16. PROFITABILITY
- **Name:** Profitability
- **Priority:** YELLOW
- **Description:** Margin changes, profitability trends, cost reduction programs, EBITDA/EBIT figures for aftermarket segments.
- **Example Signals:**
  - "Tenneco aftermarket margins improve to 14.5% after cost restructuring"
  - "ZF Sachs aftermarket segment EBITDA drops 3 points due to raw material costs"
  - "FOX Factory reports highest-ever aftermarket gross margin at 42%"

### 17. PRICING
- **Name:** Price Positioning
- **Priority:** YELLOW
- **Description:** Price changes, pricing strategy shifts, discount programs, price war indications.
- **Example Signals:**
  - "Tenneco announces 6% price increase across Monroe aftermarket range"
  - "KYB launches aggressive pricing in European market, undercutting ZF by 15%"
  - "ZF introduces tiered pricing model for Sachs aftermarket products"

### 18. BRAND_MANAGEMENT
- **Name:** Brand Management
- **Priority:** YELLOW
- **Description:** Rebranding, brand strategy changes, marketing campaigns, sponsorship deals, brand perception shifts.
- **Example Signals:**
  - "Tenneco rebrands Monroe with new visual identity and 'Ride Safe' tagline"
  - "ZF launches global aftermarket brand campaign for Sachs"
  - "KONI announces Formula 1 sponsorship to boost aftermarket brand awareness"

### 19. TALENT_POACHING
- **Name:** Talent Poaching
- **Priority:** YELLOW
- **Description:** Key hires from competitors, talent acquisition campaigns, notable personnel moves between aftermarket companies.
- **Example Signals:**
  - "ZF hires Tenneco's VP of Aftermarket Sales for Europe"
  - "KYB recruits entire digital team from competitor for e-commerce platform"
  - "Former thyssenkrupp engineer joins FOX Factory as CTO"

### 20. MANAGEMENT_CHANGES
- **Name:** Management Changes
- **Priority:** YELLOW
- **Description:** C-suite changes, board appointments, division leadership changes, organizational hierarchy shifts.
- **Example Signals:**
  - "Tenneco appoints new CEO with aftermarket background from Bosch"
  - "ZF Aftermarket division gets new President from internal promotion"
  - "KYB replaces European aftermarket leadership team"

### 21. DIGITAL_SERVICES
- **Name:** Digital Services & Training
- **Priority:** YELLOW
- **Description:** E-commerce platforms, digital tools for workshops, training programs, online catalogs, digital customer engagement.
- **Example Signals:**
  - "ZF launches 'Sachs Digital' online ordering platform for workshops"
  - "Tenneco introduces AR-based installation guide app for Monroe products"
  - "KYB rolls out global e-learning platform for aftermarket installers"

---

## GREEN Categories (3)

### 22. PRODUCT_PORTFOLIO
- **Name:** Product Portfolio
- **Priority:** GREEN
- **Description:** Standard product launches, catalog updates, product line extensions, part number additions. Routine portfolio maintenance.
- **Example Signals:**
  - "ZF adds 200 new Sachs part numbers for 2025-2026 vehicle models"
  - "Tenneco expands Monroe catalog to cover Asian vehicle parc"
  - "KYB launches new strut assembly range for European SUVs"

### 23. PRODUCTION_STRATEGY
- **Name:** Production Strategy
- **Priority:** GREEN
- **Description:** Manufacturing process changes, production volume adjustments, insourcing/outsourcing decisions, quality certifications.
- **Example Signals:**
  - "ZF shifts Sachs aftermarket shock production from Germany to Romania"
  - "KYB achieves IATF 16949 certification for new aftermarket plant"
  - "Tenneco invests in automation to increase Monroe production capacity 20%"

### 24. OE_AFTERMARKET_INFLUENCE
- **Name:** OE Influence on Aftermarket
- **Priority:** GREEN
- **Description:** How OE (Original Equipment) wins/losses affect the aftermarket pipeline. New OE contracts that will generate future aftermarket demand.
- **Example Signals:**
  - "ZF wins OE suspension contract for new BMW X series - aftermarket parts in 3 years"
  - "KYB loses Toyota OE contract to Chinese supplier - reduced aftermarket pipeline"
  - "Tenneco OE Monroe fitment on Ford F-150 ensures long-term aftermarket volume"

---

## Category Enum (Backend)

```python
from enum import Enum

class SignalCategory(str, Enum):
    # RED (14)
    M_AND_A = "M_AND_A"
    STOCK_STATUS = "STOCK_STATUS"
    RESTRUCTURING = "RESTRUCTURING"
    FACTORY_CONSTRUCTION = "FACTORY_CONSTRUCTION"
    TECH_TRENDS = "TECH_TRENDS"
    REGIONAL_STRATEGIES = "REGIONAL_STRATEGIES"
    INVESTOR_INFLUENCE = "INVESTOR_INFLUENCE"
    JOINT_VENTURES = "JOINT_VENTURES"
    TECH_PARTNERSHIPS = "TECH_PARTNERSHIPS"
    COMPANY_VISION = "COMPANY_VISION"
    DIVESTITURES = "DIVESTITURES"
    MARKET_SEGMENTATION = "MARKET_SEGMENTATION"
    SPECIFIC_INNOVATIONS = "SPECIFIC_INNOVATIONS"
    WAREHOUSE_LOGISTICS = "WAREHOUSE_LOGISTICS"

    # YELLOW (7)
    REVENUE_GROWTH = "REVENUE_GROWTH"
    PROFITABILITY = "PROFITABILITY"
    PRICING = "PRICING"
    BRAND_MANAGEMENT = "BRAND_MANAGEMENT"
    TALENT_POACHING = "TALENT_POACHING"
    MANAGEMENT_CHANGES = "MANAGEMENT_CHANGES"
    DIGITAL_SERVICES = "DIGITAL_SERVICES"

    # GREEN (3)
    PRODUCT_PORTFOLIO = "PRODUCT_PORTFOLIO"
    PRODUCTION_STRATEGY = "PRODUCTION_STRATEGY"
    OE_AFTERMARKET_INFLUENCE = "OE_AFTERMARKET_INFLUENCE"


class SignalPriority(str, Enum):
    RED = "RED"
    YELLOW = "YELLOW"
    GREEN = "GREEN"


# Default priority mapping
CATEGORY_DEFAULT_PRIORITY: dict[SignalCategory, SignalPriority] = {
    SignalCategory.M_AND_A: SignalPriority.RED,
    SignalCategory.STOCK_STATUS: SignalPriority.RED,
    SignalCategory.RESTRUCTURING: SignalPriority.RED,
    SignalCategory.FACTORY_CONSTRUCTION: SignalPriority.RED,
    SignalCategory.TECH_TRENDS: SignalPriority.RED,
    SignalCategory.REGIONAL_STRATEGIES: SignalPriority.RED,
    SignalCategory.INVESTOR_INFLUENCE: SignalPriority.RED,
    SignalCategory.JOINT_VENTURES: SignalPriority.RED,
    SignalCategory.TECH_PARTNERSHIPS: SignalPriority.RED,
    SignalCategory.COMPANY_VISION: SignalPriority.RED,
    SignalCategory.DIVESTITURES: SignalPriority.RED,
    SignalCategory.MARKET_SEGMENTATION: SignalPriority.RED,
    SignalCategory.SPECIFIC_INNOVATIONS: SignalPriority.RED,
    SignalCategory.WAREHOUSE_LOGISTICS: SignalPriority.RED,
    SignalCategory.REVENUE_GROWTH: SignalPriority.YELLOW,
    SignalCategory.PROFITABILITY: SignalPriority.YELLOW,
    SignalCategory.PRICING: SignalPriority.YELLOW,
    SignalCategory.BRAND_MANAGEMENT: SignalPriority.YELLOW,
    SignalCategory.TALENT_POACHING: SignalPriority.YELLOW,
    SignalCategory.MANAGEMENT_CHANGES: SignalPriority.YELLOW,
    SignalCategory.DIGITAL_SERVICES: SignalPriority.YELLOW,
    SignalCategory.PRODUCT_PORTFOLIO: SignalPriority.GREEN,
    SignalCategory.PRODUCTION_STRATEGY: SignalPriority.GREEN,
    SignalCategory.OE_AFTERMARKET_INFLUENCE: SignalPriority.GREEN,
}
```

---

## Category in Desktop App (C#)

```csharp
public enum SignalCategory
{
    // RED
    M_AND_A,
    STOCK_STATUS,
    RESTRUCTURING,
    FACTORY_CONSTRUCTION,
    TECH_TRENDS,
    REGIONAL_STRATEGIES,
    INVESTOR_INFLUENCE,
    JOINT_VENTURES,
    TECH_PARTNERSHIPS,
    COMPANY_VISION,
    DIVESTITURES,
    MARKET_SEGMENTATION,
    SPECIFIC_INNOVATIONS,
    WAREHOUSE_LOGISTICS,

    // YELLOW
    REVENUE_GROWTH,
    PROFITABILITY,
    PRICING,
    BRAND_MANAGEMENT,
    TALENT_POACHING,
    MANAGEMENT_CHANGES,
    DIGITAL_SERVICES,

    // GREEN
    PRODUCT_PORTFOLIO,
    PRODUCTION_STRATEGY,
    OE_AFTERMARKET_INFLUENCE
}

public enum SignalPriority
{
    RED,
    YELLOW,
    GREEN
}
```

---

## Usage Notes

1. **Default priority is based on category** but can be overridden by the ScoreAgent if context warrants it (e.g., a routine product launch that signals a major strategic shift could be elevated from GREEN to YELLOW).

2. **Admins can change both category and priority** independently. An M&A signal could be reclassified to JOINT_VENTURES if the Admin determines the initial classification was wrong.

3. **Admin priority overrides feed back into the ScoreAgent** as few-shot examples, improving future classification accuracy.

4. **The ScoreAgent must provide a confidence_score** for every classification. Scores below 0.7 are flagged for human review.
