import json
import os
import pathlib
import tempfile
import unittest
from unittest.mock import patch
from scripts import rewetting_pilot_custody_retail_review as p

DATE='2026-12-18'


def row(**kw):
    return {'armRegionName':'swedencentral','serviceName':'Storage','productName':'General Block Blob v2',
            'skuName':'Hot ZRS','type':'Consumption','currencyCode':'USD','isPrimaryMeterRegion':True,
            'meterId':'aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee','meterName':'Synthetic candidate meter',
            'productId':'fixture-prod','skuId':'fixture-sku','unitOfMeasure':'1 GB/Month',
            'tierMinimumUnits':0,'retailPrice':.023,'unitPrice':.023,
            'effectiveStartDate':'2026-12-01T00:00:00Z',**kw}


def raw(*rows,**kw):
    return json.dumps({'BillingCurrency':'USD','Count':len(rows),'Items':list(rows),
                       'NextPageLink':None,**kw}).encode()


class RetailReviewTests(unittest.TestCase):
    def inspect(self,data):
        return p.inspect(data,as_of=DATE)

    def test_candidate_rows_no_authority_no_socket(self):
        with patch('socket.socket',side_effect=AssertionError('no network')):
            out=self.inspect(raw(row()))
        self.assertEqual(out['rows'][0]['retailPrice'],'0.023')
        self.assertTrue(out['response_single_page_shape_complete'])
        self.assertFalse(out['source_transport_verified'])
        self.assertTrue(all(out[k] is False for k in p.FALSE_FLAGS))

    def test_exact_url_no_auth(self):
        from urllib.parse import urlsplit,parse_qs
        u=urlsplit(p.URL)
        self.assertEqual((u.scheme,u.hostname,u.path),('https','prices.azure.com','/api/retail/prices'))
        self.assertEqual(set(parse_qs(u.query)),{'currencyCode','$filter'})
        self.assertIsNone(u.username)

    def test_tiers_preserved_not_summed(self):
        out=self.inspect(raw(row(),row(tierMinimumUnits=50,retailPrice=.02,unitPrice=.02)))
        self.assertEqual(out['row_count'],2)
        self.assertEqual(out['rows'][1]['tierMinimumUnits'],'50')
        self.assertFalse(out['meter_selection_verified'])

    def test_duplicate_tier_date_rejected(self):
        with self.assertRaises(p.Rejected):
            self.inspect(raw(row(),row(tierMinimumUnits=0.0)))

    def test_multiple_effective_dates_preserved(self):
        out=self.inspect(raw(row(),row(effectiveStartDate='2026-11-01T00:00:00Z')))
        self.assertEqual(out['row_count'],2)

    def test_pagination_never_followed(self):
        for page in ('https://prices.azure.com/api/retail/prices?$skip=1000','',True):
            with self.assertRaises(p.Rejected):
                self.inspect(raw(row(),NextPageLink=page))

    def test_empty_count_and_wrong_shape(self):
        for data in (raw(),raw(row(),Count=2),raw(row(),Count=True),b'[]',b'{}',b'null'):
            with self.assertRaises(p.Rejected):
                self.inspect(data)

    def test_missing_continuation_field(self):
        with self.assertRaises(p.Rejected):
            self.inspect(json.dumps({'Items':[row()],'Count':1}).encode())

    def test_exact_scope_currency_and_primary(self):
        for kw in ({'armRegionName':'eastus'},{'skuName':'Hot LRS'},{'productName':'other'},
                   {'serviceName':'other'},{'type':'Reservation'},{'currencyCode':'EUR'},
                   {'isPrimaryMeterRegion':False},{'isPrimaryMeterRegion':1}):
            with self.assertRaises(p.Rejected):
                self.inspect(raw(row(**kw)))
        with self.assertRaises(p.Rejected):
            self.inspect(raw(row(),BillingCurrency='EUR'))

    def test_effective_date_and_explicit_as_of(self):
        for value in (None,'2026-12-19T00:00:00Z','2026-02-30T00:00:00Z','2026-12-01'):
            with self.assertRaises(p.Rejected):
                self.inspect(raw(row(effectiveStartDate=value)))
        with self.assertRaises(p.Rejected):
            p.inspect(raw(row()),as_of=None)

    def test_invalid_price_and_unit(self):
        for value in (-1,True,'0.02',float('nan'),float('inf'),1e-20,1e15):
            with self.assertRaises(p.Rejected):
                self.inspect(raw(row(retailPrice=value,unitPrice=value)))
        with self.assertRaises(p.Rejected):
            self.inspect(raw(row(unitPrice=.99)))

    def test_invalid_meter_and_labels(self):
        for kw in ({'meterId':'not-id'},{'unitOfMeasure':''},{'meterName':'bad\nname'},
                   {'productId':None},{'skuId':'x'*161}):
            with self.assertRaises(p.Rejected):
                self.inspect(raw(row(**kw)))

    def test_duplicate_json_keys(self):
        with self.assertRaises(p.Rejected):
            self.inspect(b'{"Count":1,'+raw(row())[1:])

    def test_byte_and_row_capacity(self):
        for data in (b'x'*(p.MAX_BYTES+1),raw(*([row()]*65)),b'',b'\xff'):
            with self.assertRaises(p.Rejected):
                self.inspect(data)

    @unittest.skipUnless(os.name=='posix','POSIX local review')
    def test_regular_file_only(self):
        with tempfile.TemporaryDirectory() as d:
            root=pathlib.Path(d)
            f=root/'raw.json';f.write_bytes(raw(row()))
            self.assertEqual(p.read_bounded(f),f.read_bytes())
            link=root/'link';link.symlink_to(f)
            with self.assertRaises((p.Rejected,OSError)):
                p.read_bounded(link)
            fifo=root/'fifo';os.mkfifo(fifo)
            with self.assertRaises((p.Rejected,OSError)):
                p.read_bounded(fifo)
            with self.assertRaises((p.Rejected,OSError)):
                p.read_bounded(root)
