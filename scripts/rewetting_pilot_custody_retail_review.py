"""Offline inspection of ONE bounded public Azure Retail Prices response.

The exact query is a discovery candidate, not a validated SKU or quote.
This module does not contact any host, authenticate, follow pagination,
select a meter/tier, choose a provider, or approve costs/provisioning.
"""
import argparse
import datetime as dt
from decimal import Decimal
import hashlib
import json
import os
import re
import stat
from urllib.parse import urlencode

MAX_BYTES=256*1024
MAX_ROWS=64
FILTERS={'armRegionName':'swedencentral','serviceName':'Storage',
         'productName':'General Block Blob v2','skuName':'Hot ZRS','priceType':'Consumption'}
URL='https://prices.azure.com/api/retail/prices?'+urlencode({
    'currencyCode':"'USD'",'$filter':' and '.join(f"{k} eq '{v}'" for k,v in FILTERS.items())})
FALSE_FLAGS=('provider_selected','price_quote_verified','total_cost_verified',
             'budget_approved','effective_permissions_verified','independent_custody_verified',
             'provisioning_authorized','execution_allowed','source_contact_authorized')


class Rejected(ValueError):
    """Fixed diagnostic only; no raw response printed on error."""


def require(ok,reason):
    if not ok:
        raise Rejected(reason)


def _unique(pairs):
    out={}
    for k,v in pairs:
        require(k not in out,'duplicate_json_key')
        out[k]=v
    return out


def _constant(_):
    raise Rejected('invalid_number')


def _number(v):
    require(type(v) in (int,Decimal),'invalid_number')
    n=Decimal(v)
    require(n.is_finite() and 0<=n<=Decimal('1000000000') and
            len(n.as_tuple().digits)<=24 and -12<=n.as_tuple().exponent<=9,'invalid_number')
    return format(n,'f')


def _label(v):
    require(type(v) is str and 0<len(v)<=160 and v.isascii() and v.isprintable()
            and v==v.strip(),'invalid_meter_label')
    return v


def _date(value):
    require(type(value) is str and re.fullmatch(r'\d{4}-\d{2}-\d{2}',value),'invalid_as_of')
    return dt.date.fromisoformat(value)


def _effective(value,as_of):
    require(type(value) is str and re.fullmatch(r'\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}(?:\.\d{1,6})?Z',value),
            'missing_or_invalid_effective_date')
    parsed=dt.datetime.fromisoformat(value.replace('Z','+00:00'))
    require(parsed.date()<=as_of,'future_meter')
    return value


def inspect(raw,*,as_of):
    require(type(raw) is bytes and 0<len(raw)<=MAX_BYTES,'response_capacity')
    try:
        date=_date(as_of)
        obj=json.loads(raw.decode('utf-8'),object_pairs_hook=_unique,
                       parse_float=Decimal,parse_constant=_constant)
        require(type(obj) is dict and type(obj.get('Items')) is list
                and type(obj.get('Count')) is int and obj['Count']==len(obj['Items']),
                'response_shape')
        require('NextPageLink' in obj and obj['NextPageLink'] is None,'pagination_incomplete')
        require(0<len(obj['Items'])<=MAX_ROWS,'empty_or_oversized_page')
        if 'BillingCurrency' in obj:
            require(obj['BillingCurrency']=='USD','currency_mismatch')
        meters=[]
        seen=set()
        for row in obj['Items']:
            require(type(row) is dict and all(row.get(k)==v for k,v in FILTERS.items()
                    if k!='priceType') and row.get('type')==FILTERS['priceType']
                    and row.get('currencyCode')=='USD','filter_mismatch')
            require(row.get('isPrimaryMeterRegion') is True,'primary_meter_not_verified')
            meter=row.get('meterId')
            require(type(meter) is str and re.fullmatch(r'[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}',meter),
                    'invalid_meter_id')
            chosen={k:_label(row.get(k)) for k in ('meterName','productId','skuId','unitOfMeasure')}
            tier=_number(row.get('tierMinimumUnits'))
            retail=_number(row.get('retailPrice'))
            unit=_number(row.get('unitPrice'))
            require(Decimal(retail)==Decimal(unit),'unit_price_mismatch')
            effective=_effective(row.get('effectiveStartDate'),date)
            key=(meter,Decimal(tier),effective)
            require(key not in seen,'duplicate_meter_tier_date')
            seen.add(key)
            meters.append({**chosen,'meterId':meter,'effectiveStartDate':effective,
                           'tierMinimumUnits':tier,'retailPrice':retail,'currencyCode':'USD'})
        meters.sort(key=lambda m:(m['meterId'],Decimal(m['tierMinimumUnits']),m['effectiveStartDate']))
        return {'schema':'pm027-public-retail-review-v1',
                'status':'candidate_meter_rows_observed_not_quote',
                'response_bytes':len(raw),'response_sha256':hashlib.sha256(raw).hexdigest(),
                'as_of':as_of,'expected_url':URL,'rows':meters,'row_count':len(meters),
                'response_single_page_shape_complete':True,'source_transport_verified':False,
                'meter_selection_verified':False,**dict.fromkeys(FALSE_FLAGS,False)}
    except Rejected:
        raise
    except (ValueError,TypeError,KeyError,RecursionError,UnicodeError,ArithmeticError):
        raise Rejected('response_invalid') from None


def read_bounded(path):
    # Read only one regular local file, never follow a FIFO/device/symlink.
    fd=os.open(path,os.O_RDONLY|os.O_NONBLOCK|os.O_NOFOLLOW)
    try:
        info=os.fstat(fd)
        require(stat.S_ISREG(info.st_mode) and 0<info.st_size<=MAX_BYTES,'response_file_shape')
        with os.fdopen(fd,'rb',closefd=False) as file:
            data=file.read(MAX_BYTES+1)
        require(len(data)==info.st_size and len(data)<=MAX_BYTES,'response_file_size')
        return data
    finally:
        os.close(fd)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    mode=parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--plan',action='store_true',help='print fixed PUBLIC query only')
    mode.add_argument('--input',help='inspect one already acquired local regular file')
    parser.add_argument('--as-of',help='explicit observation date YYYY-MM-DD, not trusted time')
    args=parser.parse_args()
    if args.plan:
        if args.as_of:
            parser.error('--as-of applies only to --input')
        print(URL)
        return 0
    try:
        report=inspect(read_bounded(args.input),as_of=args.as_of)
    except (Rejected,OSError):
        print(json.dumps({'status':'hold_invalid_or_incomplete_response',
                          **dict.fromkeys(FALSE_FLAGS,False)},sort_keys=True))
        return 2
    print(json.dumps(report,sort_keys=True,separators=(',',':')))
    return 0


if __name__=='__main__':
    raise SystemExit(main())
