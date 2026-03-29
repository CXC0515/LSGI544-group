# -*- coding: utf-8 -*-
"""
Equil 纵向对比脚本
生成 6 组对比：
1. run1 vs run2 (基准 vs 仅路网恶化)
2. run1 vs run3 (基准 vs 人群涌入无调整)
3. run1 vs run4 (基准 vs 完全体)
4. run2 vs run3 (路网恶化 vs 恶化+人群涌入)
5. run2 vs run4 (路网恶化 vs 完全体)
6. run3 vs run4 (人群涌入无调整 vs 完全体)

每个对比会生成：
- 得分折线图
- 出发时间直方图（若 trips 文件存在）
- 两个 run 各自的路网热力图（若 events 文件存在）
"""

import pandas as pd
import matplotlib.pyplot as plt
import gzip
from lxml import etree

# ======================== 通用设置 ========================
plt.rcParams['font.sans-serif'] = ['Arial Unicode MS', 'SimHei', 'DejaVu Sans']
plt.rcParams['axes.unicode_minus'] = False

# ======================== 1. 折线图 ========================
def plot_score_comparison(score_files, labels, output_file):
    """
    绘制多个 run 的平均得分折线图
    score_files: list of file paths to scorestats.txt
    labels: list of labels
    output_file: output image file name
    """
    plt.figure(figsize=(10, 6))
    for path, label in zip(score_files, labels):
        df = pd.read_csv(path, sep='\s+')
        iter_col = df.columns[0]   # 第一列是迭代次数
        score_col = df.columns[1]  # 第二列是平均得分
        plt.plot(df[iter_col], df[score_col], marker='o', label=label, linewidth=2)

    plt.xlabel('Iteration')
    plt.ylabel('Average Score')
    plt.title('Average Score Evolution')
    plt.legend()
    plt.grid(True, linestyle='--', alpha=0.7)
    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    plt.show()

# ======================== 2. 出发时间直方图 ========================
def plot_departure_comparison(trips_files, labels, output_file, bins=range(16, 21)):
    """
    绘制两个 run 的出发时间直方图并排对比
    trips_files: list of two file paths to output_trips.csv.gz
    labels: list of two labels
    output_file: output image file name
    bins: 时间区间（小时），默认 16-20 点
    """
    times = []
    for f in trips_files:
        df = pd.read_csv(f, sep=';')
        # 将 dep_time (HH:MM:SS) 转换为小时数
        df['dep_hour'] = pd.to_timedelta(df['dep_time']).dt.total_seconds() / 3600.0
        times.append(df['dep_hour'])

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 5))
    ax1.hist(times[0], bins=bins, edgecolor='black', alpha=0.7, color='skyblue')
    ax1.set_xlabel('Departure Time (hour)')
    ax1.set_ylabel('Number of Trips')
    ax1.set_title(labels[0])
    ax1.set_xticks(bins)
    ax1.grid(axis='y', linestyle='--', alpha=0.7)

    ax2.hist(times[1], bins=bins, edgecolor='black', alpha=0.7, color='salmon')
    ax2.set_xlabel('Departure Time (hour)')
    ax2.set_ylabel('Number of Trips')
    ax2.set_title(labels[1])
    ax2.set_xticks(bins)
    ax2.grid(axis='y', linestyle='--', alpha=0.7)

    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    plt.show()

# ======================== 3. 路网热力图 ========================
def plot_network_heatmap(network_file, events_file, title, output_file, time_window=(66600, 70200)):
    """
    绘制单个路网的热力图，链路颜色根据进入车辆数映射
    network_file: path to network.xml
    events_file: path to events.xml.gz (最后一次迭代)
    title: 图标题
    output_file: 输出图片文件名
    time_window: (start_sec, end_sec) 默认 18:30-19:30
    """
    # 解析网络
    tree = etree.parse(network_file)
    root = tree.getroot()
    nodes = {}
    for node in root.findall('nodes/node'):
        node_id = node.get('id')
        x = float(node.get('x'))
        y = float(node.get('y'))
        nodes[node_id] = (x, y)

    links = []
    for link in root.findall('links/link'):
        link_id = link.get('id')
        from_node = link.get('from')
        to_node = link.get('to')
        links.append({
            'id': link_id,
            'coords': (nodes[from_node], nodes[to_node])
        })

    # 解析事件统计链路流量
    volume = {}
    context = etree.iterparse(gzip.open(events_file, 'rb'), events=('end',), tag='event')
    for event, elem in context:
        if elem.get('type') == 'entered link':
            time = float(elem.get('time'))
            if time_window[0] <= time <= time_window[1]:
                link_id = elem.get('link')
                volume[link_id] = volume.get(link_id, 0) + 1
        elem.clear()
        while elem.getprevious() is not None:
            del elem.getparent()[0]

    # 绘图
    fig, ax = plt.subplots(figsize=(12, 10))
    if volume:
        max_vol = max(volume.values())
    else:
        max_vol = 1
    norm = plt.Normalize(0, max_vol)
    cmap = plt.cm.hot_r

    for link in links:
        (x1, y1), (x2, y2) = link['coords']
        vol = volume.get(link['id'], 0)
        color = cmap(norm(vol))
        ax.plot([x1, x2], [y1, y2], color=color, linewidth=3, alpha=0.8)

    ax.set_aspect('equal')
    ax.set_title(title, fontsize=14)
    ax.set_xlabel('X coordinate')
    ax.set_ylabel('Y coordinate')

    sm = plt.cm.ScalarMappable(cmap=cmap, norm=norm)
    sm.set_array([])
    cbar = plt.colorbar(sm, ax=ax, label='Number of vehicles (18:30-19:30)')
    cbar.ax.tick_params(labelsize=10)

    plt.tight_layout()
    plt.savefig(output_file, dpi=300, bbox_inches='tight')
    plt.show()

# ======================== 主程序：Equil 纵向对比 ========================
if __name__ == '__main__':
    # 定义 Equil 各 run 的路径（请根据实际文件夹名称调整）
    equil_runs = {
        'run1': {
            'score': 'equil/output_run1_it50/scorestats.txt',
            'trips': 'equil/output_run1_it50/output_trips.csv.gz',
            'events': 'equil/output_run1_it50/ITERS/it.50/50.events.xml.gz',
            'network': 'equil/network.xml',
            'name': 'Run1 (Base)'
        },
        'run2': {
            'score': 'equil/output_run2/scorestats.txt',
            'trips': 'equil/output_run2/output_trips.csv.gz',
            'events': 'equil/output_run2/ITERS/it.50/50.events.xml.gz',
            'network': 'equil/network_mod1.xml',
            'name': 'Run2 (Network degradation only)'
        },
        'run3': {
            'score': 'equil/output_run3/scorestats.txt',
            'trips': 'equil/output_run3/output_trips.csv.gz',
            'events': 'equil/output_run3/ITERS/it.50/50.events.xml.gz',
            'network': 'equil/network_mod1.xml',
            'name': 'Run3 (Crowd influx, no adjust)'
        },
        'run4': {
            'score': 'equil/output_run4/scorestats.txt',
            'trips': 'equil/output_run4/output_trips.csv.gz',
            'events': 'equil/output_run4/ITERS/it.50/50.events.xml.gz',
            'network': 'equil/network_mod1.xml',
            'name': 'Run4 (Full: heavy penalty + time adjust)'
        }
    }

    # 6 组纵向对比 (A, B, prefix)
    comparisons = [
        ('run1', 'run2', 'run1_vs_run2'),
        ('run1', 'run3', 'run1_vs_run3'),
        ('run1', 'run4', 'run1_vs_run4'),
        ('run2', 'run3', 'run2_vs_run3'),
        ('run2', 'run4', 'run2_vs_run4'),
        ('run3', 'run4', 'run3_vs_run4')
    ]

    for a, b, prefix in comparisons:
        print(f"正在生成对比: {a} vs {b}")

        # 1. 得分折线图
        plot_score_comparison(
            [equil_runs[a]['score'], equil_runs[b]['score']],
            [equil_runs[a]['name'], equil_runs[b]['name']],
            f'equil_{prefix}_score.png'
        )

        # 2. 出发时间直方图（需要两个 trips 文件都存在）
        try:
            plot_departure_comparison(
                [equil_runs[a]['trips'], equil_runs[b]['trips']],
                [equil_runs[a]['name'], equil_runs[b]['name']],
                f'equil_{prefix}_departure.png'
            )
        except Exception as e:
            print(f"跳过出发时间直方图 {a} vs {b}: {e}")

        # 3. 热力图（分别生成两个 run 的热力图）
        for r in [a, b]:
            try:
                plot_network_heatmap(
                    equil_runs[r]['network'],
                    equil_runs[r]['events'],
                    equil_runs[r]['name'],
                    f'equil_{r}_heatmap.png'
                )
            except Exception as e:
                print(f"跳过热力图 {r}: {e}")

    print("所有 Equil 纵向对比已完成。")
