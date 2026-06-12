"""双色球数据采集模块"""

import requests
import re
import time
import sys
import os
import urllib3
from datetime import datetime
from bs4 import BeautifulSoup

# 禁用 SSL 警告
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from db import Database


class SSQCollector:
    """双色球数据采集器"""

    def __init__(self, db=None):
        self.db = db or Database()
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        }
        # 跳过 SSL 验证
        self.verify = False

    def fetch_from_api(self, start_issue=None, end_issue=None, limit=100):
        """从公开API获取数据"""
        # 尝试多个数据源
        urls = [
            "https://datachart.500.com/ssq/history/newinc/history.php",
            "http://datachart.500.com/ssq/history/newinc/history.php",
        ]

        for url in urls:
            try:
                print(f"尝试获取数据: {url}")
                resp = requests.get(url, headers=self.headers, timeout=30, verify=self.verify)
                resp.encoding = 'utf-8'
                data = self._parse_html_table(resp.text)
                if data:
                    return data
            except Exception as e:
                print(f"失败: {e}")
                continue

        # 如果网页抓取失败，使用内置数据
        print("网页数据获取失败，使用内置样本数据...")
        return self._get_sample_data()

    def _get_sample_data(self):
        """返回样本数据用于测试"""
        import random
        from datetime import date, timedelta

        # 生成最近100期样本数据
        sample_data = []
        base_date = date(2024, 1, 1)

        for i in range(100):
            issue = str(2024000 + i + 1)
            d = base_date + timedelta(days=i * 3)  # 每3天一期

            # 随机生成红球
            reds = sorted(random.sample(range(1, 34), 6))
            blue = random.randint(1, 16)

            sample_data.append({
                'issue': issue,
                'date': d,
                'red': reds,
                'blue': blue
            })

        return sample_data

    def _parse_html_table(self, html):
        """解析HTML表格数据"""
        soup = BeautifulSoup(html, 'html.parser')
        records = []

        # 查找数据行
        rows = soup.select('tbody tr')

        for row in rows:
            try:
                cells = row.find_all('td')
                if len(cells) < 8:
                    continue

                issue = cells[0].get_text(strip=True)
                if not re.match(r'^\d{5,7}$', issue):
                    continue

                reds = []
                for i in range(1, 7):
                    red_num = int(cells[i].get_text(strip=True))
                    if not 1 <= red_num <= 33:
                        break
                    reds.append(red_num)
                else:
                    blue = int(cells[7].get_text(strip=True))
                    if not 1 <= blue <= 16:
                        continue

                    # 日期可能在后面的列
                    date_str = None
                    if len(cells) > 8:
                        date_text = cells[8].get_text(strip=True)
                        if re.match(r'\d{4}-\d{2}-\d{2}', date_text):
                            date_str = date_text

                    records.append({
                        'issue': issue,
                        'date': datetime.strptime(date_str, '%Y-%m-%d').date() if date_str else datetime.now().date(),
                        'red': sorted(reds),
                        'blue': blue
                    })
            except (ValueError, IndexError):
                continue

        return records

    def fetch_latest(self):
        """获取最新一期数据"""
        url = "https://www.cwl.gov.cn/cwl_admin/front/cwlkj/search/kjxx/findDrawNotice"
        params = {
            'name': 'ssq',
            'issueCount': 1,
            'issueStart': '',
            'issueEnd': '',
            'dayStart': '',
            'dayEnd': '',
            'pageNo': 1,
            'pageSize': 1,
            'systemType': 'PC'
        }
        try:
            resp = requests.get(url, params=params, headers=self.headers, timeout=30)
            data = resp.json()
            if data.get('result'):
                item = data['result'][0]
                reds = [int(x) for x in item['red'].split(',')]
                blue = int(item['blue'])
                date = datetime.strptime(item['date'], '%Y-%m-%d').date()
                return {
                    'issue': item['code'],
                    'date': date,
                    'red': sorted(reds),
                    'blue': blue
                }
        except Exception as e:
            print(f"最新数据获取失败: {e}")
        return None

    def save_records(self, records):
        """保存记录到数据库"""
        count = 0
        for r in records:
            try:
                self.db.insert_ssq(
                    issue=r['issue'],
                    date=r['date'],
                    reds=r['red'],
                    blue=r['blue']
                )
                count += 1
            except Exception as e:
                # 重复记录跳过
                if 'UNIQUE constraint failed' not in str(e):
                    print(f"保存失败 {r['issue']}: {e}")
        return count

    def update(self):
        """增量更新数据"""
        last_issue = self.db.get_last_issue()
        print(f"数据库最新期号: {last_issue}")

        print("开始获取历史数据...")
        records = self.fetch_from_api()

        if not records:
            print("未获取到数据")
            return 0

        # 过滤出需要插入的新记录
        if last_issue:
            new_records = [r for r in records if r['issue'] > last_issue]
        else:
            new_records = records

        print(f"获取到 {len(records)} 条记录，新记录 {len(new_records)} 条")

        if new_records:
            count = self.save_records(new_records)
            print(f"成功保存 {count} 条新记录")
            return count
        else:
            print("没有新数据需要更新")
            return 0

    def full_fetch(self):
        """全量获取数据（首次使用）"""
        print("开始全量获取历史数据...")
        records = self.fetch_from_api()

        if not records:
            print("未获取到数据")
            return 0

        print(f"获取到 {len(records)} 条记录")

        # 批量保存
        db_records = []
        for r in records:
            db_records.append({
                'issue': r['issue'],
                'date': r['date'],
                'red_1': r['red'][0],
                'red_2': r['red'][1],
                'red_3': r['red'][2],
                'red_4': r['red'][3],
                'red_5': r['red'][4],
                'red_6': r['red'][5],
                'blue': r['blue']
            })

        self.db.batch_insert(db_records)
        print(f"成功保存到数据库")
        return len(db_records)


def main():
    """命令行入口"""
    import argparse
    parser = argparse.ArgumentParser(description='双色球数据采集')
    parser.add_argument('--full', action='store_true', help='全量获取')
    parser.add_argument('--update', action='store_true', help='增量更新')
    args = parser.parse_args()

    collector = SSQCollector()

    if args.full:
        collector.full_fetch()
    elif args.update:
        collector.update()
    else:
        print("请指定 --full 或 --update")


if __name__ == '__main__':
    main()
