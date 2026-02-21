import datetime
import uuid

def generate_uti(trade):
    """
    Implements RBI 2027 waterfall logic.
    Returns (uti, generator)
    """
    now = datetime.datetime.now().strftime('%Y%m%d%H%M%S')
    if trade.get('is_cleared'):
        generator = "CCP (CCIL)"
        uti = f"CCIL{now}{uuid.uuid4().hex[:20]}"
    elif trade.get('platform') == 'ETP':
        generator = "ETP Platform"
        uti = f"ETP{now}{uuid.uuid4().hex[:20]}"
    elif trade.get('is_cross_border'):
        generator = "Clearing Member"
        uti = f"CM{now}{uuid.uuid4().hex[:24]}"
    elif trade.get('role') == 'creator':
        generator = trade.get('bank_a_lei')
        uti = f"BANK{now}{uuid.uuid4().hex[:32]}"[:52]
    else:  # receiver
        generator = trade.get('bank_b_lei')
        uti = f"CPTY{now}{uuid.uuid4().hex[:32]}"[:52]
    return uti, generator
