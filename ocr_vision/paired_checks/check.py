"""Recheck seven FY2024 DART cells. Use --ir to also read the Samsung presentation."""
import argparse
import csv
import html
import re
import subprocess
from decimal import Decimal, ROUND_HALF_UP
from functools import lru_cache
from pathlib import Path
from urllib.request import urlopen


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


@lru_cache(maxsize=2)
def read_table(url):
    require(url.startswith('https://dart.fss.or.kr/report/viewer.do?'), 'DART URL 오류')
    with urlopen(url, timeout=30) as r:
        doc = r.read().decode('utf-8')
    # Limited to these two viewer sections. Retain row and column boundaries.
    rows = []
    for row in re.findall(r'<tr\b[^>]*>(.*?)</tr>', doc, re.I | re.S):
        cells = re.findall(r'<t[dh]\b[^>]*>(.*?)</t[dh]>', row, re.I | re.S)
        rows.append([html.unescape(re.sub('<[^>]*>', '', t)).strip() for t in cells])
    return rows


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--ir', action='store_true', help='삼성전자 IR PDF도 대조 (pdftotext 필요)')
    args = cli.parse_args()
    with Path(__file__).with_name('finance_checks.csv').open(encoding='utf-8-sig') as f:
        data = list(csv.DictReader(f))
    require(len(data) == 7, '표본 수 오류')
    if args.ir:
        ir_url = 'https://images.samsung.com/kdp/ir/events/2024/2024_4Q_conference_kor.pdf'
        with urlopen(ir_url, timeout=45) as response:
            pdf = response.read()
        lines = subprocess.check_output(
            ['pdftotext', '-f', '6', '-l', '6', '-layout', '-', '-'], input=pdf, timeout=20
        ).decode('utf-8').splitlines()
        require(any("FY'24" in line and '조원' in line for line in lines), 'IR 머리글 변경')
    webzen = {}
    ir_count = 0
    for d in data:
        label, term = d['account_raw'], d['term']
        rows = read_table(d['viewer_url'])
        stmt = {'IS': '연결 손익계산서', 'CIS': '연결 포괄손익계산서'}[d['statement']]
        require([stmt] in rows and [term + ' 2024.01.01 부터 2024.12.31 까지'] in rows,
                '연결 범위 또는 회계기간 확인 실패')
        header, = [r for r in rows if term in r]
        values, = [r for r in rows if r and r[0] == label]
        require(values[header.index(term)] == d['display_value'], label + ' 값 불일치')
        unit = d['display_unit']
        require(['(단위 : ' + unit + ')'] in rows or '(단위 : ' + unit + ')' in label, label + ' 단위 오류')
        amount = int(d['display_value'].replace(',', '')) * {'원': 1, '백만원': 10**6}[unit]
        require(amount == int(d['krw']), label + ' 원 단위 환산 오류')
        if d['issuer'] == '웹젠':
            webzen[label] = amount
            continue
        ref = Decimal(amount)
        if d['ir_unit'] == '조원':
            ref = (ref / 10**12).quantize(Decimal('0.1'), rounding=ROUND_HALF_UP)
        require(ref == Decimal(d['ir_value'].replace(',', '')), label + ' IR 환산 불일치')
        if args.ir:
            row, = [s.strip() for s in lines if s.startswith(d['ir_label'] + ' ')]
            # The FY24 amount is the fifth period. EPS has no intervening percentage columns.
            cols = row[len(d['ir_label']):].split()
            require(cols[4 if '주당' in label else 7] == d['ir_value'], label + ' IR 원문 불일치')
            ir_count += 1
    require(webzen['게임매출액'] + webzen['기타수익(매출액)'] == webzen['영업수익 (주36)'], '웹젠 합계 오류')
    print('DART 7/7 · 웹젠 부분합 1/1 · IR 환산 3/3 · IR PDF ' +
          (f'{ir_count}/3' if args.ir else '미조회'))


if __name__ == '__main__':
    main()
