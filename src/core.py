import json
import math
import re
from datetime import datetime

MAX_CHARS = 1_000_000
BAT = ('battery_ev', 'battery_industrial', 'battery_lmt')
EVI = BAT[:2]
ELE = ('electronics',)
ALL = BAT + ELE
R, O = 'required', 'recommended'

# (field, label, kind, level, product types it applies to)
SPECS = [
    ('batteryId', 'Unique battery identifier', 'str', R, BAT),
    ('manufacturerName', 'Manufacturer name', 'str', R, ALL),
    ('manufacturerId', 'Manufacturer economic operator identifier', 'str', R, ALL),
    ('manufacturingPlace', 'Manufacturing place', 'str', R, BAT),
    ('manufacturingDate', 'Manufacturing date', 'date', R, ALL),
    ('dataCarrierUrl', 'Data carrier (QR) URL', 'carrier', R, ALL),
    ('euDeclarationOfConformityUrl', 'EU declaration of conformity URL', 'url', R, ALL),
    ('batteryChemistry', 'Battery chemistry', 'str', R, BAT),
    ('batteryWeightKg', 'Battery weight (kg)', 'pos', R, BAT),
    ('ratedCapacityAh', 'Rated capacity (Ah)', 'pos', R, BAT),
    ('nominalVoltageV', 'Nominal voltage (V)', 'pos', R, BAT),
    ('ratedEnergyKwh', 'Rated energy (kWh)', 'pos', R, EVI),
    ('hazardousSubstances', 'Hazardous substances list', 'strlist', R, BAT),
    ('carbonFootprintKgCo2ePerKwh', 'Carbon footprint (kg CO2e per kWh)', 'nonneg', R, EVI),
    ('carbonFootprintStudyUrl', 'Carbon footprint study URL', 'url', R, EVI),
    ('recycledContentCobaltPercent', 'Recycled cobalt share (%)', 'pct', R, EVI),
    ('recycledContentLeadPercent', 'Recycled lead share (%)', 'pct', R, EVI),
    ('recycledContentLithiumPercent', 'Recycled lithium share (%)', 'pct', R, EVI),
    ('recycledContentNickelPercent', 'Recycled nickel share (%)', 'pct', R, EVI),
    ('stateOfHealthPercent', 'State of health (%)', 'pct', O, EVI),
    ('expectedLifetimeCycles', 'Expected lifetime (cycles)', 'posint', O, BAT),
    ('dismantlingInstructionsUrl', 'Dismantling instructions URL', 'url', O, BAT),
    ('gtin', 'GTIN', 'gtin', R, ELE),
    ('productName', 'Product name', 'str', R, ELE),
    ('modelIdentifier', 'Model identifier', 'str', R, ELE),
    ('manufacturingCountry', 'Manufacturing country (ISO 3166-1 alpha-2)', 'country', R, ELE),
    ('productWeightKg', 'Product weight (kg)', 'pos', R, ELE),
    ('substancesOfConcern', 'Substances of concern list', 'strlist', R, ELE),
    ('recycledContentPercent', 'Recycled content (%)', 'pct', R, ELE),
    ('disposalInstructionsUrl', 'Disposal and recycling instructions URL', 'url', R, ELE),
    ('repairabilityScore', 'Repairability score (0-10)', 'score10', O, ELE),
    ('sparePartsAvailabilityYears', 'Spare parts availability (years)', 'nonnegint', O, ELE),
    ('softwareUpdateYears', 'Software update support (years)', 'nonnegint', O, ELE),
    ('energyEfficiencyClass', 'Energy efficiency class (A-G)', 'class', O, ELE),
]

URL_RE = re.compile(r'https?://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(:[0-9]+)?([/?#]\S*)?')
LINK_GTIN_RE = re.compile(r'/01/([0-9]+)(?=[/?#]|$)')


def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def _int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def _gtin_error(d):
    if not re.fullmatch('[0-9]{8,14}', d) or len(d) not in (8, 12, 13, 14):
        return 'must be a GTIN with 8, 12, 13 or 14 digits'
    total = sum(int(c) * (3 if i % 2 == 0 else 1) for i, c in enumerate(reversed(d[:-1])))
    if (10 - total % 10) % 10 != int(d[-1]):
        return 'has an invalid GS1 check digit'
    return None


def _url_error(v):
    if not isinstance(v, str) or len(v) > 2000 or not URL_RE.fullmatch(v):
        return 'must be a valid http(s) URL'
    return None


def _check(kind, v):
    if kind == 'str':
        if not isinstance(v, str) or not v.strip():
            return 'must be a non-empty text'
        if len(v) > 500:
            return 'must be at most 500 characters'
    elif kind == 'date':
        if not isinstance(v, str) or not re.fullmatch('[0-9]{4}-[0-9]{2}(-[0-9]{2})?', v):
            return 'must be a date as YYYY-MM-DD or YYYY-MM'
        try:
            datetime.strptime(v, '%Y-%m-%d' if len(v) == 10 else '%Y-%m')
        except ValueError:
            return 'is not a real calendar date'
    elif kind == 'url':
        return _url_error(v)
    elif kind == 'carrier':
        err = _url_error(v)
        if err:
            return err
        m = LINK_GTIN_RE.search(v)
        if m:
            g = _gtin_error(m.group(1))
            if g:
                return 'contains a GS1 Digital Link GTIN that ' + g
    elif kind == 'gtin':
        if not isinstance(v, str):
            return 'must be a GTIN given as text of digits'
        return _gtin_error(v)
    elif kind == 'country':
        if not isinstance(v, str) or not re.fullmatch('[A-Z]{2}', v):
            return 'must be a 2-letter uppercase ISO country code'
    elif kind == 'class':
        if v not in ('A', 'B', 'C', 'D', 'E', 'F', 'G'):
            return 'must be one of A, B, C, D, E, F, G'
    elif kind == 'strlist':
        if not isinstance(v, list) or len(v) > 500 or any(not isinstance(x, str) or not x.strip() for x in v):
            return 'must be a list (max 500) of non-empty texts'
    elif kind == 'pos':
        if not _num(v) or v <= 0:
            return 'must be a number greater than 0'
    elif kind == 'nonneg':
        if not _num(v) or v < 0:
            return 'must be a number of 0 or more'
    elif kind == 'pct':
        if not _num(v) or v < 0 or v > 100:
            return 'must be a number between 0 and 100'
    elif kind == 'score10':
        if not _num(v) or v < 0 or v > 10:
            return 'must be a number between 0 and 10'
    elif kind == 'posint':
        if not _int(v) or v <= 0:
            return 'must be a whole number greater than 0'
    elif kind == 'nonnegint':
        if not _int(v) or v < 0:
            return 'must be a whole number of 0 or more'
    return None


def _missing(v):
    return v is None or (isinstance(v, str) and not v.strip())


def run(data: dict) -> list[dict]:
    ptype = data.get('productType')
    if not isinstance(ptype, str) or ptype not in ALL:
        raise ValueError('"productType" must be one of: ' + ', '.join(ALL))
    passport = data.get('passport')
    if isinstance(passport, str):
        if len(passport) > MAX_CHARS:
            raise ValueError(f'"passport" is longer than {MAX_CHARS} characters')
        try:
            passport = json.loads(passport)
        except ValueError:
            raise ValueError('"passport" is not valid JSON')
    if not isinstance(passport, dict):
        raise ValueError('"passport" must be a JSON object')
    if len(json.dumps(passport, default=str)) > MAX_CHARS:
        raise ValueError(f'"passport" is longer than {MAX_CHARS} characters')
    only = data.get('onlyProblems', False)
    if not isinstance(only, bool):
        raise ValueError('"onlyProblems" must be true or false')

    rows = []
    stats = {}
    known = set()
    for key, label, kind, level, types in SPECS:
        if ptype not in types:
            continue
        known.add(key)
        v = passport.get(key)
        if _missing(v):
            status, msg = 'missing', 'Field is missing or empty'
        else:
            err = _check(kind, v)
            if err:
                status, msg = 'invalid', f'{label} {err}'
            else:
                status, msg = 'ok', 'OK'
        stats[(level, status)] = stats.get((level, status), 0) + 1
        if only and status == 'ok':
            continue
        shown = None if _missing(v) else json.dumps(v, ensure_ascii=False)[:120]
        rows.append({
            'rowType': 'check',
            'status': status,
            'field': key,
            'label': label,
            'level': level,
            'message': msg,
            'value': shown,
        })

    req_ok = stats.get((R, 'ok'), 0)
    req_missing = stats.get((R, 'missing'), 0)
    req_invalid = stats.get((R, 'invalid'), 0)
    req_total = req_ok + req_missing + req_invalid
    summary = {
        'rowType': 'summary',
        'status': 'ok',
        'productType': ptype,
        'passed': req_ok == req_total,
        'requiredTotal': req_total,
        'requiredOk': req_ok,
        'requiredMissing': req_missing,
        'requiredInvalid': req_invalid,
        'recommendedMissing': stats.get((O, 'missing'), 0),
        'recommendedInvalid': stats.get((O, 'invalid'), 0),
        'completenessPercent': round(100 * req_ok / req_total, 1) if req_total else 100.0,
        'unknownFields': sorted(str(k) for k in passport if k not in known),
    }
    return [summary] + rows
