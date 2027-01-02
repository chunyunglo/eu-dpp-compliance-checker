# Digital Product Passport (DPP) Checker: EU Battery

Check battery and electronics Digital Product Passport (DPP) data against a field-level checklist inspired by the EU Battery Regulation and the Ecodesign for Sustainable Products Regulation (ESPR). Send your passport data as JSON and get back a summary plus one row per field telling you what is OK, missing or invalid.

**Important:** this is a data-quality checklist with about 20 core fields per product type and its own simplified camelCase field names. It is **not** the official full data model, not legal advice and not a certification. Product-specific ESPR rules (delegated acts) are still being adopted, so the electronics checklist is a generic baseline.

## What it checks

- Required and recommended fields per product type (`battery_ev`, `battery_industrial`, `battery_lmt`, `electronics`)
- Dates (`YYYY-MM-DD` or `YYYY-MM`), URLs, percentages (0-100), positive numbers, ISO country codes
- GTIN format and GS1 check digit
- GS1 Digital Link: if `dataCarrierUrl` contains `/01/<GTIN>`, the GTIN check digit is verified
- Unknown field names are listed in `unknownFields`, which helps catch typos

Everything runs offline. No data leaves the Actor and nothing is fetched from the URLs you provide.

### Fields

All battery types: `batteryId`, `manufacturerName`, `manufacturerId`, `manufacturingPlace`, `manufacturingDate`, `dataCarrierUrl`, `euDeclarationOfConformityUrl`, `batteryChemistry`, `batteryWeightKg`, `ratedCapacityAh`, `nominalVoltageV`, `hazardousSubstances` (list), and recommended `expectedLifetimeCycles`, `dismantlingInstructionsUrl`.

EV and industrial batteries additionally: `ratedEnergyKwh`, `carbonFootprintKgCo2ePerKwh`, `carbonFootprintStudyUrl`, `recycledContentCobaltPercent`, `recycledContentLeadPercent`, `recycledContentLithiumPercent`, `recycledContentNickelPercent`, and recommended `stateOfHealthPercent`.

Electronics: `gtin`, `productName`, `modelIdentifier`, `manufacturerName`, `manufacturerId`, `manufacturingCountry`, `manufacturingDate`, `productWeightKg`, `substancesOfConcern` (list), `recycledContentPercent`, `disposalInstructionsUrl`, `dataCarrierUrl`, `euDeclarationOfConformityUrl`, and recommended `repairabilityScore` (0-10), `sparePartsAvailabilityYears`, `softwareUpdateYears`, `energyEfficiencyClass` (A-G).

An empty list for `hazardousSubstances` or `substancesOfConcern` counts as declared (nothing to report).

## Input example

```json
{
  "productType": "electronics",
  "onlyProblems": true,
  "passport": {
    "gtin": "4006381333931",
    "productName": "Example Phone X",
    "manufacturerName": "Example Devices Oy",
    "manufacturingDate": "2025-05"
  }
}
```

## Output example

The first row is always the summary. The other rows are one per checked field.

```json
{"rowType":"summary","status":"ok","productType":"electronics","passed":false,"requiredTotal":13,"requiredOk":4,"requiredMissing":9,"requiredInvalid":0,"recommendedMissing":4,"recommendedInvalid":0,"completenessPercent":30.8,"unknownFields":[]}
{"rowType":"check","status":"missing","field":"modelIdentifier","label":"Model identifier","level":"required","message":"Field is missing or empty","value":null}
```

`status` on a check row is `ok`, `missing` or `invalid`. The summary row has `status: ok` when the check ran; `passed` tells you whether all required fields are valid. Bad input (unknown product type, unparsable passport) fails the run with a clear error message.

## For AI agents (MCP)

This Actor works as an MCP tool through Apify's MCP server. One call validates one passport and returns the full report. Copy-paste input:

```json
{"productType":"battery_ev","passport":{"batteryId":"BAT-1","manufacturerName":"Example Cells GmbH"},"onlyProblems":true}
```

Read the first row (`rowType: summary`): `passed` is the verdict, `requiredMissing` and `requiredInvalid` are the counts. Then use the `field` and `message` of the problem rows to fix the data. One call costs US$0.005 (one `check` event).

## Pricing

US$0.005 per passport checked (pay per event). Runs are tiny and finish in seconds.

## Limits

- Passport JSON up to 1,000,000 characters
- Lists up to 500 items, text values up to 500 characters
- Checks format and completeness only; it cannot verify that values are true or that the linked documents exist
- Not an official or complete implementation of any regulation

## Credits

No third-party code is used. The checklist is our own simplification informed by the public texts of Regulation (EU) 2023/1542 (Battery Regulation, Article 77 and Annex XIII) and Regulation (EU) 2024/1781 (ESPR, digital product passport provisions), and by the public GS1 GTIN check digit algorithm and GS1 Digital Link URL syntax. Upstream open-source project: none (license: not applicable). This Actor is not affiliated with TracePass, GS1 or the European Union.


---
**Hosted version:** [Apify Store](https://apify.com/chun_yung_lo/eu-dpp-compliance-checker) · **Docs:** [https://chunyunglo.github.io/afw-tools/eu-dpp-compliance-checker/](https://chunyunglo.github.io/afw-tools/eu-dpp-compliance-checker/)
