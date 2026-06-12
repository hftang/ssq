"""双色球统计分析模块"""

import pandas as pd
import numpy as np
from collections import Counter


class SSQAnalyzer:
    """双色球统计分析器"""

    def __init__(self, df):
        """
        Args:
            df: pandas DataFrame，包含 issue, date, red_1~red_6, blue 列
        """
        self.df = df.copy()
        self._prepare_data()

    def _prepare_data(self):
        """预处理数据"""
        # 确保按期号升序
        self.df = self.df.sort_values('issue', ascending=True).reset_index(drop=True)

        # 提取红球列表
        self.df['reds'] = self.df[['red_1', 'red_2', 'red_3', 'red_4', 'red_5', 'red_6']].values.tolist()
        self.df['reds'] = self.df['reds'].apply(lambda x: [int(i) for i in x])

    def frequency(self, window=None, ball_type='red'):
        """
        计算号码出现频率

        Args:
            window: 分析期数窗口，None表示全历史
            ball_type: 'red' 或 'blue'

        Returns:
            dict: {号码: {'count': 出现次数, 'pct': 百分比}}
        """
        df = self.df.tail(window) if window else self.df

        if ball_type == 'red':
            all_nums = []
            for reds in df['reds']:
                all_nums.extend(reds)
            total = len(df) * 6
            num_range = range(1, 34)
        else:
            all_nums = df['blue'].tolist()
            total = len(df)
            num_range = range(1, 17)

        counter = Counter(all_nums)
        result = {}
        for num in num_range:
            count = counter.get(num, 0)
            result[num] = {
                'count': count,
                'pct': round(count / total * 100, 2) if total > 0 else 0
            }

        return result

    def missing_values(self):
        """
        计算遗漏值（距上次出现的期数）

        Returns:
            tuple: (red_missing, blue_missing)
                - red_missing: dict {号码: 遗漏期数}
                - blue_missing: dict {号码: 遗漏期数}
        """
        red_missing = {}
        blue_missing = {}

        # 红球遗漏
        for num in range(1, 34):
            found = False
            for i in range(len(self.df) - 1, -1, -1):
                if num in self.df.iloc[i]['reds']:
                    red_missing[num] = len(self.df) - 1 - i
                    found = True
                    break
            if not found:
                red_missing[num] = len(self.df)

        # 蓝球遗漏
        for num in range(1, 17):
            found = False
            for i in range(len(self.df) - 1, -1, -1):
                if self.df.iloc[i]['blue'] == num:
                    blue_missing[num] = len(self.df) - 1 - i
                    found = True
                    break
            if not found:
                blue_missing[num] = len(self.df)

        return red_missing, blue_missing

    def hot_cold(self, window=30):
        """
        热号/冷号分析

        Args:
            window: 分析期数

        Returns:
            tuple: (hot_red, cold_red, hot_blue, cold_blue)
        """
        freq_red = self.frequency(window=window, ball_type='red')
        freq_blue = self.frequency(window=window, ball_type='blue')

        # 按频率排序
        sorted_red = sorted(freq_red.items(), key=lambda x: x[1]['count'], reverse=True)
        sorted_blue = sorted(freq_blue.items(), key=lambda x: x[1]['count'], reverse=True)

        # 热号：频率高的前10个，冷号：频率低的后10个
        hot_red = [x[0] for x in sorted_red[:10]]
        cold_red = [x[0] for x in sorted_red[-10:]]
        hot_blue = [x[0] for x in sorted_blue[:5]]
        cold_blue = [x[0] for x in sorted_blue[-5:]]

        return hot_red, cold_red, hot_blue, cold_blue

    def odd_even_ratio(self, window=None):
        """
        奇偶比分析

        Returns:
            Counter: {(奇数个数, 偶数个数): 出现次数}
        """
        df = self.df.tail(window) if window else self.df

        ratios = []
        for _, row in df.iterrows():
            odd = sum(1 for x in row['reds'] if x % 2 == 1)
            even = 6 - odd
            ratios.append(f"{odd}:{even}")

        return Counter(ratios)

    def zone_distribution(self, window=None):
        """
        区间分布分析 (01-11, 12-22, 23-33)

        Returns:
            Counter: {(zone1, zone2, zone3): 出现次数}
        """
        df = self.df.tail(window) if window else self.df

        distributions = []
        for _, row in df.iterrows():
            z1 = sum(1 for x in row['reds'] if 1 <= x <= 11)
            z2 = sum(1 for x in row['reds'] if 12 <= x <= 22)
            z3 = sum(1 for x in row['reds'] if 23 <= x <= 33)
            distributions.append(f"{z1}:{z2}:{z3}")

        return Counter(distributions)

    def sum_values(self, window=None):
        """
        和值分析

        Returns:
            list: 每期和值
        """
        df = self.df.tail(window) if window else self.df
        return df['reds'].apply(lambda x: sum(x)).tolist()

    def span_values(self, window=None):
        """
        跨度分析（最大号-最小号）

        Returns:
            list: 每期跨度
        """
        df = self.df.tail(window) if window else self.df
        return df['reds'].apply(lambda x: max(x) - min(x)).tolist()

    def repeat_numbers(self):
        """
        重号分析（与上一期相同的号码个数）

        Returns:
            list: 每期重号个数
        """
        repeats = [0]  # 第一期没有上一期
        for i in range(1, len(self.df)):
            current = set(self.df.iloc[i]['reds'])
            previous = set(self.df.iloc[i - 1]['reds'])
            repeats.append(len(current & previous))

        return repeats

    def consecutive_numbers(self):
        """
        连号分析（相邻号码对）

        Returns:
            Counter: {(连号对数): 出现次数}
        """
        results = []
        for _, row in self.df.iterrows():
            reds = sorted(row['reds'])
            pairs = sum(1 for i in range(len(reds) - 1) if reds[i + 1] - reds[i] == 1)
            results.append(pairs)

        return Counter(results)

    def ac_value(self, window=None):
        """
        AC值分析（号码组合复杂度）

        AC值 = 不同差值的个数 - (号码个数 - 1)

        Returns:
            list: 每期AC值
        """
        df = self.df.tail(window) if window else self.df

        ac_values = []
        for _, row in df.iterrows():
            reds = sorted(row['reds'])
            diffs = set()
            for i in range(len(reds)):
                for j in range(i + 1, len(reds)):
                    diffs.add(reds[j] - reds[i])
            ac = len(diffs) - (len(reds) - 1)
            ac_values.append(ac)

        return ac_values

    def trend_data(self, n=50):
        """
        获取近N期走势图数据

        Returns:
            dict: 包含期号列表和各指标走势
        """
        df = self.df.tail(n)

        return {
            'issues': df['issue'].tolist(),
            'sum': self.sum_values(window=n),
            'span': self.span_values(window=n),
            'ac': self.ac_value(window=n),
            'odd_even': self.odd_even_ratio(window=n),
        }

    def summary_stats(self):
        """
        汇总统计信息

        Returns:
            dict: 包含各种统计指标的汇总
        """
        total = len(self.df)
        latest = self.df.iloc[-1] if total > 0 else None

        # 频率分析
        freq_red = self.frequency(ball_type='red')
        freq_blue = self.frequency(ball_type='blue')

        # 最常出现的号码
        most_common_red = sorted(freq_red.items(), key=lambda x: x[1]['count'], reverse=True)[:6]
        most_common_blue = sorted(freq_blue.items(), key=lambda x: x[1]['count'], reverse=True)[:3]

        # 和值统计
        sums = self.sum_values()

        return {
            'total_periods': total,
            'latest_issue': latest['issue'] if latest is not None else None,
            'latest_date': latest['date'] if latest is not None else None,
            'latest_reds': latest['reds'] if latest is not None else [],
            'latest_blue': int(latest['blue']) if latest is not None else None,
            'most_common_red': most_common_red,
            'most_common_blue': most_common_blue,
            'avg_sum': round(np.mean(sums), 1) if sums else 0,
            'std_sum': round(np.std(sums), 1) if sums else 0,
        }
