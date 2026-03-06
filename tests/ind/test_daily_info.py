import time
import traceback

from hikyuu.interactive import *

log_file = open("/Users/regan/quant/hikyuu/test_daily_info_output.log", "w")

def log(msg):
    print(msg, flush=True)
    log_file.write(msg + "\n")
    log_file.flush()

try:
    sm = StockManager.instance()
    log(f'datadir: {sm.datadir()}')

    import os
    db_path = sm.datadir() + "/daily_info.db"
    log(f'db_path: {db_path}')
    log(f'db_path exists: {os.path.exists(db_path)}')

    stks = [s for s in sm if s.valid and s.type == constant.STOCKTYPE_A]
    log(f'Total A stocks: {len(stks)}')
    log(f'stks[0]: {stks[0].market_code}')

    q = Query(-100)
    db_path = "/Users/regan/quant/hikyuu/daily_info.db"
    log(f'Using db_path: {db_path}')

    log("About to call DAILY_INFO for stks[0]...")
    t0 = time.time()
    r0 = DAILY_INFO(stks[0].get_kdata(q), 'industry', db_path)
    t1 = time.time()
    log(f'stks[0] first call: {(t1-t0)*1000:.1f} ms, size={len(r0)}')

    log("About to call DAILY_INFO for stks[1]...")
    t2 = time.time()
    r1 = DAILY_INFO(stks[1].get_kdata(q), 'industry', db_path)
    t3 = time.time()
    log(f'stks[1] first call: {(t3-t2)*1000:.1f} ms, size={len(r1)}')

    t4 = time.time()
    r2 = DAILY_INFO(stks[2].get_kdata(q), 'industry', db_path)
    t5 = time.time()
    log(f'stks[2] first call: {(t5-t4)*1000:.1f} ms, size={len(r2)}')

    count = min(3000, len(stks))
    log(f'--- Batch test: {count} stocks ---')
    t_start = time.time()
    results = [DAILY_INFO(s.get_kdata(q), 'industry', db_path) for s in stks[:count]]
    t_end = time.time()
    log(f'Batch {count} stocks total: {(t_end-t_start)*1000:.1f} ms')
    log(f'Average per stock: {(t_end-t_start)*1000/count:.2f} ms')

    log('=== TEST DONE ===')
except Exception as e:
    traceback.print_exc()
    traceback.print_exc(file=log_file)
finally:
    log_file.close()