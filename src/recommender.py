"""双色球号码推荐模块"""

import random
import sys
import os
import numpy as np

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from analyzer import SSQAnalyzer


class SSQRecommender:
    """双色球号码推荐器"""

    def __init__(self, analyzer):
        """
        Args:
            analyzer: SSQAnalyzer 实例
        """
        self.analyzer = analyzer

    def recommend(self, strategy='balanced', count=1):
        """
        推荐号码

        Args:
            strategy: 'hot', 'cold', 'balanced', 'random'
            count: 推荐注数

        Returns:
            list: [{'reds': [6个红球], 'blue': 1个蓝球, 'reason': '推荐理由'}]
        """
        results = []
        for _ in range(count):
            if strategy == 'hot':
                result = self._recommend_hot()
            elif strategy == 'cold':
                result = self._recommend_cold()
            elif strategy == 'balanced':
                result = self._recommend_balanced()
            elif strategy == 'random':
                result = self._recommend_random()
            else:
                result = self._recommend_balanced()
            results.append(result)

        return results

    def _recommend_hot(self):
        """偏向热号的推荐"""
        hot_red, cold_red, hot_blue, cold_blue = self.analyzer.hot_cold(window=30)
        missing_red, missing_blue = self.analyzer.missing_values()

        # 从热号中选择4-5个，从非冷号中选择1-2个
        reds_pool = hot_red.copy()
        extras = [n for n in range(1, 34) if n not in hot_red and n not in cold_red]
        reds_pool.extend(random.sample(extras, min(2, len(extras))))

        reds = sorted(random.sample(reds_pool, 6))
        blue = random.choice(hot_blue)

        return {
            'reds': reds,
            'blue': blue,
            'reason': '偏向热号（近30期高频出现）'
        }

    def _recommend_cold(self):
        """偏向冷号的推荐"""
        hot_red, cold_red, hot_blue, cold_blue = self.analyzer.hot_cold(window=30)
        missing_red, missing_blue = self.analyzer.missing_values()

        # 选择遗漏值高的号码（可能"该出了"）
        high_missing = sorted(missing_red.items(), key=lambda x: x[1], reverse=True)[:15]
        pool = [x[0] for x in high_missing]

        reds = sorted(random.sample(pool, 6))
        blue = random.choice([x[0] for x in sorted(missing_blue.items(), key=lambda x: x[1], reverse=True)[:5]])

        return {
            'reds': reds,
            'blue': blue,
            'reason': '偏向冷号（长期未出，遗漏值高）'
        }

    def _recommend_balanced(self):
        """平衡推荐"""
        freq_red = self.analyzer.frequency(window=50, ball_type='red')
        freq_blue = self.analyzer.frequency(window=50, ball_type='blue')
        missing_red, missing_blue = self.analyzer.missing_values()

        # 综合频率和遗漏值评分
        scores = {}
        for num in range(1, 34):
            # 频率得分（归一化到0-1）
            freq_score = freq_red[num]['pct'] / 100

            # 遗漏值得分（适度遗漏加分，过高减分）
            miss = missing_red[num]
            if miss <= 5:
                miss_score = 0.3  # 近期出现过
            elif miss <= 15:
                miss_score = 0.8  # 适度遗漏，可能该出
            elif miss <= 30:
                miss_score = 0.5  # 较长遗漏
            else:
                miss_score = 0.2  # 过长遗漏，可能继续遗漏

            scores[num] = freq_score * 0.4 + miss_score * 0.6

        # 按得分排序，选择前15个作为候选池
        candidates = sorted(scores.items(), key=lambda x: x[1], reverse=True)[:15]
        pool = [x[0] for x in candidates]

        # 确保奇偶平衡
        reds = self._balance_odd_even(pool)

        # 蓝球选择
        blue_scores = {}
        for num in range(1, 17):
            freq_score = freq_blue[num]['pct'] / 100
            miss = missing_blue[num]
            miss_score = min(miss / 20, 1)
            blue_scores[num] = freq_score * 0.5 + miss_score * 0.5

        blue_candidates = sorted(blue_scores.items(), key=lambda x: x[1], reverse=True)[:5]
        blue = random.choice([x[0] for x in blue_candidates])

        return {
            'reds': sorted(reds),
            'blue': blue,
            'reason': '平衡策略（综合频率和遗漏值）'
        }

    def _recommend_random(self):
        """纯随机推荐"""
        reds = sorted(random.sample(range(1, 34), 6))
        blue = random.randint(1, 16)

        return {
            'reds': reds,
            'blue': blue,
            'reason': '随机选号'
        }

    def _balance_odd_even(self, pool, target_ratio='3:3'):
        """确保奇偶平衡"""
        odds = [n for n in pool if n % 2 == 1]
        evens = [n for n in pool if n % 2 == 0]

        if target_ratio == '3:3':
            odd_count, even_count = 3, 3
        elif target_ratio == '4:2':
            odd_count, even_count = 4, 2
        elif target_ratio == '2:4':
            odd_count, even_count = 2, 4
        else:
            odd_count, even_count = 3, 3

        # 如果池中某类不足，调整
        if len(odds) < odd_count:
            odd_count = len(odds)
            even_count = 6 - odd_count
        elif len(evens) < even_count:
            even_count = len(evens)
            odd_count = 6 - even_count

        selected = random.sample(odds, odd_count) + random.sample(evens, even_count)
        return selected[:6]

    def analyze_combination(self, reds, blue):
        """分析一个号码组合的统计特征"""
        if len(reds) != 6 or not all(1 <= x <= 33 for x in reds):
            return {'error': '红球应为6个，范围01-33'}
        if not 1 <= blue <= 16:
            return {'error': '蓝球范围01-16'}

        reds = sorted(reds)

        # 奇偶比
        odd = sum(1 for x in reds if x % 2 == 1)
        even = 6 - odd

        # 区间分布
        z1 = sum(1 for x in reds if 1 <= x <= 11)
        z2 = sum(1 for x in reds if 12 <= x <= 22)
        z3 = sum(1 for x in reds if 23 <= x <= 33)

        # 和值
        total = sum(reds)

        # 跨度
        span = max(reds) - min(reds)

        # 连号
        pairs = sum(1 for i in range(len(reds) - 1) if reds[i + 1] - reds[i] == 1)

        # AC值
        diffs = set()
        for i in range(len(reds)):
            for j in range(i + 1, len(reds)):
                diffs.add(reds[j] - reds[i])
        ac = len(diffs) - 5

        # 频率统计
        freq_red = self.analyzer.frequency(ball_type='red')
        freq_blue = self.analyzer.frequency(ball_type='blue')

        return {
            'reds': reds,
            'blue': blue,
            'odd_even': f"{odd}:{even}",
            'zones': f"{z1}:{z2}:{z3}",
            'sum': total,
            'span': span,
            'consecutive_pairs': pairs,
            'ac_value': ac,
            'avg_frequency': round(np.mean([freq_red[n]['pct'] for n in reds]), 2),
            'blue_frequency': freq_blue[blue]['pct'],
        }
