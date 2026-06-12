"""双色球分析系统 - Streamlit Web 界面"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime, date
import sys
import os

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from db import Database
from collector import SSQCollector
from analyzer import SSQAnalyzer
from recommender import SSQRecommender


def load_data():
    """加载数据"""
    db = Database()
    return db.to_dataframe()


def get_analyzer(df):
    """获取分析器实例"""
    return SSQAnalyzer(df)


def display_header():
    """显示页面头部"""
    st.title("双色球分析系统")

    # 免责声明
    st.warning(
        "**免责声明：** 本系统基于历史数据统计分析，仅供参考。"
        "彩票开奖为独立随机事件，任何分析都不能提高中奖概率。"
        "请理性购彩，量力而行。"
    )


def display_sidebar():
    """显示侧边栏"""
    st.sidebar.header("设置")

    # 分析期数范围
    st.sidebar.subheader("分析参数")
    window = st.sidebar.slider(
        "分析期数",
        min_value=10,
        max_value=500,
        value=100,
        step=10,
        help="选择用于分析的历史期数"
    )

    # 推荐策略
    st.sidebar.subheader("推荐策略")
    strategy = st.sidebar.selectbox(
        "选号策略",
        ['balanced', 'hot', 'cold', 'random'],
        format_func=lambda x: {
            'balanced': '平衡策略',
            'hot': '热号策略',
            'cold': '冷号策略',
            'random': '随机选号'
        }.get(x, x)
    )

    # 推荐注数
    num_recommends = st.sidebar.number_input(
        "推荐注数",
        min_value=1,
        max_value=10,
        value=3
    )

    return window, strategy, num_recommends


def display_latest(df):
    """显示最新开奖信息"""
    st.subheader("最新一期开奖")

    if df.empty:
        st.warning("暂无数据")
        return

    latest = df.iloc[0]

    col1, col2 = st.columns([3, 1])

    with col1:
        st.markdown(f"**期号：** {latest['issue']}  **日期：** {latest['date']}")

        # 显示红球
        reds_html = " ".join(
            f'<span style="background-color: #e74c3c; color: white; padding: 5px 12px; border-radius: 50%; margin: 2px; font-weight: bold;">{n:02d}</span>'
            for n in [latest['red_1'], latest['red_2'], latest['red_3'],
                      latest['red_4'], latest['red_5'], latest['red_6']]
        )

        # 显示蓝球
        blue_html = f'<span style="background-color: #3498db; color: white; padding: 5px 12px; border-radius: 50%; margin: 2px; font-weight: bold;">{int(latest["blue"]):02d}</span>'

        st.markdown(f"**红球：** {reds_html}  **蓝球：** {blue_html}", unsafe_allow_html=True)


def display_frequency_chart(analyzer, window):
    """显示频率图表"""
    st.subheader("号码出现频率")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**红球频率**")
        freq_red = analyzer.frequency(window=window, ball_type='red')

        numbers = [f'{n:02d}' for n in range(1, 34)]
        counts = [freq_red[n]['count'] for n in range(1, 34)]

        fig = go.Figure(data=[
            go.Bar(
                x=numbers,
                y=counts,
                marker_color='#e74c3c',
                text=counts,
                textposition='auto',
            )
        ])
        fig.update_layout(
            xaxis_title="号码",
            yaxis_title="出现次数",
            height=400,
            margin=dict(l=0, r=0, t=0, b=0)
        )
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown("**蓝球频率**")
        freq_blue = analyzer.frequency(window=window, ball_type='blue')

        numbers = [f'{n:02d}' for n in range(1, 17)]
        counts = [freq_blue[n]['count'] for n in range(1, 17)]

        fig = go.Figure(data=[
            go.Bar(
                x=numbers,
                y=counts,
                marker_color='#3498db',
                text=counts,
                textposition='auto',
            )
        ])
        fig.update_layout(
            xaxis_title="号码",
            yaxis_title="出现次数",
            height=400,
            margin=dict(l=0, r=0, t=0, b=0)
        )
        st.plotly_chart(fig, use_container_width=True)


def display_missing_values(analyzer):
    """显示遗漏值"""
    st.subheader("当前遗漏值")

    red_missing, blue_missing = analyzer.missing_values()

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("**红球遗漏**")
        df_red = pd.DataFrame([
            {'号码': f'{n:02d}', '遗漏期数': red_missing[n]}
            for n in range(1, 34)
        ])
        df_red = df_red.sort_values('遗漏期数', ascending=False).reset_index(drop=True)
        st.dataframe(df_red.head(15), use_container_width=True)

    with col2:
        st.markdown("**蓝球遗漏**")
        df_blue = pd.DataFrame([
            {'号码': f'{n:02d}', '遗漏期数': blue_missing[n]}
            for n in range(1, 17)
        ])
        df_blue = df_blue.sort_values('遗漏期数', ascending=False).reset_index(drop=True)
        st.dataframe(df_blue, use_container_width=True)


def display_pattern_analysis(analyzer, window):
    """显示规律分析"""
    st.subheader("规律分析")

    col1, col2, col3 = st.columns(3)

    with col1:
        st.markdown("**奇偶比分布**")
        odd_even = analyzer.odd_even_ratio(window=window)
        labels = list(odd_even.keys())
        values = list(odd_even.values())

        fig = px.pie(
            names=labels,
            values=values,
            color_discrete_sequence=px.colors.qualitative.Set2
        )
        fig.update_layout(height=350, margin=dict(l=0, r=0, t=0, b=0))
        st.plotly_chart(fig, use_container_width=True)

    with col2:
        st.markdown("**区间分布**")
        zones = analyzer.zone_distribution(window=window)
        labels = list(zones.keys())
        values = list(zones.values())

        fig = px.pie(
            names=labels,
            values=values,
            color_discrete_sequence=px.colors.qualitative.Pastel
        )
        fig.update_layout(height=350, margin=dict(l=0, r=0, t=0, b=0))
        st.plotly_chart(fig, use_container_width=True)

    with col3:
        st.markdown("**连号分布**")
        consecutive = analyzer.consecutive_numbers()
        labels = [f'{k}对' for k in sorted(consecutive.keys())]
        values = [consecutive[k] for k in sorted(consecutive.keys())]

        fig = px.pie(
            names=labels,
            values=values,
            color_discrete_sequence=px.colors.qualitative.Vivid
        )
        fig.update_layout(height=350, margin=dict(l=0, r=0, t=0, b=0))
        st.plotly_chart(fig, use_container_width=True)


def display_sum_trend(analyzer, window):
    """显示和值走势图"""
    st.subheader("和值走势")

    df = analyzer.df.tail(window)
    sums = analyzer.sum_values(window=window)
    issues = df['issue'].tolist()

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=issues,
        y=sums,
        mode='lines+markers',
        name='和值',
        line=dict(color='#e74c3c', width=2),
        marker=dict(size=4)
    ))

    # 添加平均线
    avg = sum(sums) / len(sums)
    fig.add_hline(y=avg, line_dash="dash", line_color="gray",
                  annotation_text=f"平均值: {avg:.1f}")

    fig.update_layout(
        xaxis_title="期号",
        yaxis_title="和值",
        height=400,
        margin=dict(l=0, r=0, t=0, b=0)
    )
    st.plotly_chart(fig, use_container_width=True)


def display_recommendations(recommender, strategy, count):
    """显示推荐号码"""
    st.subheader("号码推荐")

    st.markdown(f"**策略：** {'平衡策略' if strategy == 'balanced' else '热号策略' if strategy == 'hot' else '冷号策略' if strategy == 'cold' else '随机选号'}")

    recommendations = recommender.recommend(strategy=strategy, count=count)

    for i, rec in enumerate(recommendations, 1):
        st.markdown(f"**第 {i} 注：**")

        # 显示红球
        reds_html = " ".join(
            f'<span style="background-color: #e74c3c; color: white; padding: 5px 12px; border-radius: 50%; margin: 2px; font-weight: bold;">{n:02d}</span>'
            for n in rec['reds']
        )

        # 显示蓝球
        blue_html = f'<span style="background-color: #3498db; color: white; padding: 5px 12px; border-radius: 50%; margin: 2px; font-weight: bold;">{rec["blue"]:02d}</span>'

        st.markdown(f"红球：{reds_html}  蓝球：{blue_html}", unsafe_allow_html=True)
        st.caption(f"推荐理由：{rec['reason']}")
        st.divider()


def display_custom_analysis(recommender):
    """自定义号码分析"""
    st.subheader("自定义号码分析")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("输入红球号码（01-33，用逗号分隔）")
        red_input = st.text_input("红球", "01,05,12,18,25,33", key="custom_red")

    with col2:
        st.markdown("输入蓝球号码（01-16）")
        blue_input = st.number_input("蓝球", min_value=1, max_value=16, value=7, key="custom_blue")

    if st.button("分析"):
        try:
            reds = [int(x.strip()) for x in red_input.split(',')]
            if len(reds) != 6:
                st.error("请输入6个红球号码")
                return

            result = recommender.analyze_combination(reds, blue_input)

            if 'error' in result:
                st.error(result['error'])
                return

            st.markdown("**分析结果：**")
            st.json(result)
        except ValueError:
            st.error("请输入有效的数字")


def main():
    """主函数"""
    display_header()

    # 加载数据
    df = load_data()

    if df.empty:
        st.info("暂无数据，请先运行数据采集。")
        st.code("python src/collector.py --full", language="bash")
        return

    # 侧边栏设置
    window, strategy, num_recommends = display_sidebar()

    # 获取分析器
    analyzer = get_analyzer(df)
    recommender = SSQRecommender(analyzer)

    # 显示各个模块
    display_latest(df)
    st.divider()

    display_frequency_chart(analyzer, window)
    st.divider()

    display_missing_values(analyzer)
    st.divider()

    display_pattern_analysis(analyzer, window)
    st.divider()

    display_sum_trend(analyzer, window)
    st.divider()

    display_recommendations(recommender, strategy, num_recommends)
    st.divider()

    display_custom_analysis(recommender)

    # 底部信息
    st.divider()
    st.caption(f"数据库共 {len(df)} 期数据 | 最后更新：{datetime.now().strftime('%Y-%m-%d %H:%M')}")


if __name__ == '__main__':
    main()
