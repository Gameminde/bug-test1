"""
Enviso Elite Evidence Logger
Phase 0 Infrastructure - Clean telemetry for distributed testing
"""
import requests
import json
import csv
import os
from datetime import datetime, timezone
from typing import Optional, Dict, Any

# Evidence log file
EVIDENCE_LOG = 'evidence_log.csv'
EVIDENCE_JSON = 'evidence_log.json'

class EvidenceLogger:
    """Clean telemetry for elite distributed testing"""
    
    MUST_CAPTURE_HEADERS = [
        'x-request-id',
        'x-trace-id', 
        'x-correlation-id',
        'trace-id',
        'correlation-id',
        'request-id',
    ]
    
    MUST_CAPTURE_FIELDS = [
        'orderId', 'order_id', 'orderNumber',
        'ticketId', 'ticket_id', 'ticketNumber', 'barcodeId',
        'transactionId', 'transaction_id', 'paymentAttemptId',
        'basketId', 'basket_id',
        'reservationId', 'bookingId',
        'status', 'state', 'paymentStatus', 'refundStatus', 
        'ownershipStatus', 'tenantId', 'userId'
    ]
    
    def __init__(self, log_dir: str = '.'):
        self.log_dir = log_dir
        self.evidence = []
        self._init_csv()
    
    def _init_csv(self):
        """Initialize CSV with headers if not exists"""
        csv_path = os.path.join(self.log_dir, EVIDENCE_LOG)
        if not os.path.exists(csv_path):
            with open(csv_path, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    'timestamp_utc', 'account', 'tenant_id', 
                    'endpoint', 'method', 'status_code',
                    'request_id', 'correlation_id',
                    'captured_ids', 'captured_states', 
                    'response_summary', 'notes'
                ])
    
    def extract_headers(self, response: requests.Response) -> Dict[str, str]:
        """Extract must-capture headers from response"""
        captured = {}
        for header in self.MUST_CAPTURE_HEADERS:
            for key in response.headers:
                if key.lower() == header.lower():
                    captured[header] = response.headers[key]
        return captured
    
    def extract_fields(self, data: Any) -> Dict[str, Any]:
        """Recursively extract must-capture fields from response JSON"""
        captured = {}
        
        def extract_recursive(obj, prefix=''):
            if isinstance(obj, dict):
                for key, value in obj.items():
                    if key in self.MUST_CAPTURE_FIELDS:
                        captured[f'{prefix}{key}'] = value
                    if isinstance(value, (dict, list)):
                        extract_recursive(value, f'{prefix}{key}.')
            elif isinstance(obj, list):
                for i, item in enumerate(obj[:3]):  # Limit to first 3
                    extract_recursive(item, f'{prefix}[{i}].')
        
        extract_recursive(data)
        return captured
    
    def log(self, 
            endpoint: str,
            method: str,
            response: requests.Response,
            account: str = 'unknown',
            tenant_id: str = 'unknown',
            notes: str = '') -> Dict:
        """Log a request/response with full telemetry"""
        
        timestamp = datetime.now(timezone.utc).isoformat()
        
        # Extract headers
        headers = self.extract_headers(response)
        request_id = headers.get('x-request-id', headers.get('request-id', ''))
        correlation_id = headers.get('x-correlation-id', headers.get('correlation-id', ''))
        
        # Extract response fields
        try:
            data = response.json() if response.text else {}
        except:
            data = {}
        
        fields = self.extract_fields(data)
        
        # Separate IDs and states
        ids = {k: v for k, v in fields.items() if 'id' in k.lower() or 'number' in k.lower()}
        states = {k: v for k, v in fields.items() if 'status' in k.lower() or 'state' in k.lower()}
        
        # Response summary
        response_summary = response.text[:200] if response.text else ''
        
        # Create evidence record
        record = {
            'timestamp_utc': timestamp,
            'account': account,
            'tenant_id': tenant_id,
            'endpoint': endpoint,
            'method': method,
            'status_code': response.status_code,
            'request_id': request_id,
            'correlation_id': correlation_id,
            'captured_ids': json.dumps(ids),
            'captured_states': json.dumps(states),
            'response_summary': response_summary,
            'notes': notes,
            'full_headers': dict(response.headers),
            'full_data': data
        }
        
        self.evidence.append(record)
        
        # Append to CSV
        csv_path = os.path.join(self.log_dir, EVIDENCE_LOG)
        with open(csv_path, 'a', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                record['timestamp_utc'], record['account'], record['tenant_id'],
                record['endpoint'], record['method'], record['status_code'],
                record['request_id'], record['correlation_id'],
                record['captured_ids'], record['captured_states'],
                record['response_summary'], record['notes']
            ])
        
        return record
    
    def save_json(self):
        """Save full evidence log to JSON"""
        json_path = os.path.join(self.log_dir, EVIDENCE_JSON)
        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(self.evidence, f, indent=2, default=str)
    
    def print_summary(self):
        """Print evidence summary"""
        print(f'\n{"="*70}')
        print(f'EVIDENCE LOG SUMMARY - {len(self.evidence)} entries')
        print(f'{"="*70}')
        
        for e in self.evidence:
            print(f'\n[{e["timestamp_utc"][:19]}] {e["method"]} {e["endpoint"]}')
            print(f'  Status: {e["status_code"]} | Tenant: {e["tenant_id"]}')
            if e['captured_ids'] != '{}':
                print(f'  IDs: {e["captured_ids"]}')
            if e['captured_states'] != '{}':
                print(f'  States: {e["captured_states"]}')
            if e['request_id']:
                print(f'  Request-ID: {e["request_id"]}')


# Global logger instance
logger = EvidenceLogger()


def api_call(method: str, endpoint: str, jwt: str, tenant_key: str, 
             data: Optional[Dict] = None, account: str = 'test', 
             tenant_id: str = 'unknown', notes: str = '') -> Dict:
    """Make API call with automatic evidence logging"""
    
    headers = {
        'Authorization': f'Bearer {jwt}',
        'x-tenantsecretkey': tenant_key,
        'Content-Type': 'application/json',
        'Accept': 'application/json'
    }
    
    url = f'https://api.staging-enviso.io{endpoint}'
    
    try:
        if method.upper() == 'GET':
            response = requests.get(url, headers=headers, timeout=30)
        elif method.upper() == 'POST':
            response = requests.post(url, headers=headers, json=data, timeout=30)
        elif method.upper() == 'PUT':
            response = requests.put(url, headers=headers, json=data, timeout=30)
        elif method.upper() == 'DELETE':
            response = requests.delete(url, headers=headers, timeout=30)
        else:
            raise ValueError(f'Unknown method: {method}')
        
        record = logger.log(
            endpoint=endpoint,
            method=method,
            response=response,
            account=account,
            tenant_id=tenant_id,
            notes=notes
        )
        
        return {
            'status': response.status_code,
            'data': record['full_data'],
            'ids': json.loads(record['captured_ids']),
            'states': json.loads(record['captured_states']),
            'request_id': record['request_id']
        }
        
    except Exception as e:
        return {'status': 0, 'error': str(e)}


if __name__ == '__main__':
    print('Evidence Logger initialized.')
    print(f'CSV log: {EVIDENCE_LOG}')
    print(f'JSON log: {EVIDENCE_JSON}')
    print('\nUsage:')
    print('  from evidence_logger import api_call, logger')
    print('  result = api_call("GET", "/endpoint", jwt, key)')
    print('  logger.print_summary()')
