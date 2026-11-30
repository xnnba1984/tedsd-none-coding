"""Figures from the aggregate results: the article Figure (two panels), the share of all-None records by jurisdiction
and year, and Massachusetts and New Jersey trends. Writes PNG and PDF files to RESULTS/figures."""
import json
import sys
from pathlib import Path

import matplotlib
import numpy as np
import pandas as pd

matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch, Rectangle

sys.path.insert(0, str(Path(__file__).resolve().parent))
from config import RESULTS

RD, FD = RESULTS, RESULTS / 'figures'
FD.mkdir(parents=True, exist_ok=True)
plt.rcParams.update({'font.family': 'Arial', 'font.size': 8, 'axes.linewidth': 0.6, 'xtick.major.width': 0.6,
                     'ytick.major.width': 0.6, 'pdf.fonttype': 42, 'svg.fonttype': 'none'})
INK, MUTED, GRID, AX = '#0b0b0b', '#4a4945', '#e4e3dc', '#b9b8ae'
FREQ_C, NONE_C, OFF_C = '#eb6834', '#2a78d6', '#104281'   # frequency fields only, None counted as no use, official table


def style(ax, grid_axis='y'):
    for s in ['top', 'right']:
        ax.spines[s].set_visible(False)
    for s in ['left', 'bottom']:
        ax.spines[s].set_color(AX)
    ax.tick_params(colors=MUTED, labelsize=8)
    if grid_axis:
        ax.grid(axis=grid_axis, color=GRID, lw=0.6)
        ax.set_axisbelow(True)


def save(fig, name):
    for ext in ('png', 'pdf'):
        fig.savefig(FD / f'{name}.{ext}', dpi=400, facecolor='white',
                    metadata={'Creator': None, 'Producer': None} if ext == 'pdf' else {'Software': None})
    plt.close(fig)


def fx(v, k=1):
    s = f'{v:.{k}f}'
    return s.rstrip('0').rstrip('.') if '.' in s else s


def ordinal(n):
    return f'{n}{"th" if 10 <= n % 100 <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(n % 10, "th")}'


# ---------------------------------------------------------------- Figure (article)
R = pd.read_csv(RD / 'jurisdiction_rates_2018_2024.csv')
off = json.load(open(RD / 'nj_table18_official.json'))
rep = pd.read_csv(RD / 'nj_table18_replication.csv')
fig = plt.figure(figsize=(7.0, 3.7))
axA = fig.add_axes([0.085, 0.27, 0.33, 0.62])
axB = fig.add_axes([0.665, 0.27, 0.32, 0.62])
style(axA)
for _, r in R.iterrows():
    if r.STFIPS in (25, 34):
        continue
    axA.plot([0, 1], [100 * r.F_rate, 100 * r.S1_rate], color='#c9c8c0', lw=0.6, zorder=1)
    axA.plot([0, 1], [100 * r.F_rate, 100 * r.S1_rate], 'o', color='#c9c8c0', ms=2.2, zorder=1)
for s, nm in [(34, 'NJ'), (25, 'MA')]:
    r = R[R.STFIPS == s].iloc[0]
    y0, y1 = 100 * r.F_rate, 100 * r.S1_rate
    axA.plot([0, 1], [y0, y1], color=INK, lw=1.4, zorder=3, solid_capstyle='round')
    axA.plot(0, y0, 'o', color=FREQ_C, ms=4.6, mec='white', mew=0.6, zorder=4)
    axA.plot(1, y1, 'o', color=NONE_C, ms=4.6, mec='white', mew=0.6, zorder=4)
    axA.text(-0.08, y0, f'{nm} {fx(y0)}% ({ordinal(int(r.F_rank))})', fontsize=8, color=INK, ha='right', va='center')
    axA.text(1.08, y1, f'{fx(y1)}% ({ordinal(int(r.S1_rank))})', fontsize=8, color=INK, ha='left', va='center')
axA.set_xlim(-1.0, 1.8)
axA.set_ylim(0, 100)
axA.set_xticks([0, 1])
axA.set_xticklabels(['Dropped', 'Counted as no use\nin MA and NJ'], fontsize=8, color=INK)
axA.set_xlabel('Handling of all-None discharge records', fontsize=8, color=INK, labelpad=6)
axA.set_yticks(range(0, 101, 20))
axA.set_ylabel('No use at discharge, %', fontsize=8, color=INK)
axA.spines['bottom'].set_visible(False)
axA.tick_params(axis='x', length=0)
fig.text(0.01, 0.955, f'A  {len(R)} jurisdictions, 2018 to 2024 (rank in parentheses)', fontsize=8, color=INK, ha='left', va='bottom')
LV = ['Short-term residential', 'Long-term residential', 'Intensive outpatient', 'Outpatient']
OFFKEY = {'Short-term residential': 'Short-term Residential(SR)', 'Long-term residential': 'Long-term Residential(LR)',
          'Intensive outpatient': 'Intensive Outpatient (IO)', 'Outpatient': 'Outpatient (OP)'}
o24 = off['FY2026']
style(axB, grid_axis='x')
for i, lv in enumerate(LV):
    y = len(LV) - 1 - i
    od = o24[OFFKEY[lv]]
    po = 100 * od['B_abstinent_T2_among_users'][0] / od['B_users_T1']
    s = rep[(rep.year == 2024) & (rep.level == lv) & (rep.convention == 'S3')].iloc[0]
    f = rep[(rep.year == 2024) & (rep.level == lv) & (rep.convention == 'F')].iloc[0]
    axB.plot([f.pct_T2_users, max(po, s.pct_T2_users)], [y, y], color=GRID, lw=1.0, zorder=1)
    axB.plot(po, y + 0.13, 's', color=OFF_C, ms=4.4, mec='white', mew=0.5, zorder=3)
    axB.plot(s.pct_T2_users, y - 0.13, 'o', color=NONE_C, ms=4.6, mec='white', mew=0.5, zorder=3)
    axB.plot(f.pct_T2_users, y, 'o', color=FREQ_C, ms=4.6, mec='white', mew=0.5, zorder=3)
    axB.text(f.pct_T2_users, y + 0.24, f'{int(f.eligible):,} of {int(f.after_exclusions):,}', fontsize=7, color=MUTED, ha='center', va='bottom')
axB.set_yticks(range(len(LV)))
axB.set_yticklabels(LV[::-1], fontsize=8, color=INK)
axB.tick_params(axis='y', length=0)
axB.set_xlim(0, 100)
axB.set_ylim(-0.6, len(LV) - 0.35)
axB.set_xticks(range(0, 101, 20))
axB.set_xlabel('Abstinent from drugs at discharge, %', fontsize=8, color=INK)
fig.text(0.47, 0.955, 'B  New Jersey, 2024, clients using drugs at admission', fontsize=8, color=INK, ha='left', va='bottom')
hand = [Line2D([0], [0], marker='s', color='white', markerfacecolor=OFF_C, markersize=5, lw=0),
        Line2D([0], [0], marker='o', color='white', markerfacecolor=NONE_C, markersize=5, lw=0),
        Line2D([0], [0], marker='o', color='white', markerfacecolor=FREQ_C, markersize=5, lw=0)]
fig.legend(hand, ['Federal block grant table', 'Public-use file, None counted as no use', 'Public-use file, frequency fields only'],
           loc='lower left', bbox_to_anchor=(0.47, 0.0), ncol=1, frameon=False, fontsize=7.5, handletextpad=0.3, labelcolor=INK)
save(fig, 'figure')

# ---------------------------------------------------------------- share of all-None records by jurisdiction and year
sy = pd.read_csv(RD / 'all_none_share_jurisdiction_year_2015_2024.csv')
piv = sy.pivot(index='state', columns='year', values='allnone')
keep = piv.max(1) >= 0.05
piv = piv[keep].sort_values(by=list(piv.columns)[::-1], ascending=False)
cols = ['#ffffff', '#dbe9fb', '#b3d0f5', '#7fb0ee', '#4f8fe3', '#2a6fc9', '#1b4f99', '#0d2f63']
edges = [0, 0.01, 0.05, 0.1, 0.2, 0.4, 0.6, 0.8, 1.01]


def colour(v):
    if np.isnan(v):
        return '#ecebe5'
    return cols[int(np.searchsorted(edges, v, side='right') - 1)]


fig, ax = plt.subplots(figsize=(7.0, 0.32 * len(piv) + 1.1))
years = list(piv.columns)
for i, st in enumerate(piv.index):
    for j, yv in enumerate(years):
        v = piv.loc[st, yv]
        ax.add_patch(Rectangle((j, -i - 1), 1, 1, facecolor=colour(v), edgecolor='white', lw=0.8))
        if not np.isnan(v) and v >= 0.05:
            ax.text(j + 0.5, -i - 0.5, f'{100 * v:.0f}', fontsize=6.5, ha='center', va='center', color='white' if v >= 0.4 else INK)
ax.set_xlim(0, len(years))
ax.set_ylim(-len(piv), 0)
ax.set_xticks(np.arange(len(years)) + 0.5)
ax.set_xticklabels([str(y) for y in years], fontsize=8)
ax.xaxis.tick_top()
ax.set_yticks(-np.arange(len(piv)) - 0.5)
ax.set_yticklabels(piv.index, fontsize=8, color=INK)
ax.tick_params(length=0, colors=MUTED)
for s in ax.spines.values():
    s.set_visible(False)
hand = [Patch(facecolor=c, edgecolor=AX if c == '#ffffff' else c, lw=0.5) for c in cols] + [Patch(facecolor='#ecebe5', edgecolor='#ecebe5')]
ax.legend(hand, ['<1%', '1%–5%', '5%–10%', '10%–20%', '20%–40%', '40%–60%', '60%–80%', '≥80%', 'No records'], loc='upper left',
          bbox_to_anchor=(0, -0.01), ncol=9, frameon=False, fontsize=7, handlelength=1.0, columnspacing=0.6, handletextpad=0.3)
save(fig, 'all_none_share_by_jurisdiction_year')

# ---------------------------------------------------------------- Massachusetts and New Jersey trends
tr = pd.read_csv(RD / 'ma_nj_trend_2015_2024.csv')
fig, axs = plt.subplots(1, 2, figsize=(7.0, 2.6), sharey=True)
for ax, st, nm in [(axs[0], 'MA', 'Massachusetts'), (axs[1], 'NJ', 'New Jersey')]:
    g = tr[tr.state == st].sort_values('year')
    style(ax)
    ax.plot(g.year, 100 * g.N_share_of_known, 'o-', color=FREQ_C, ms=3.4, lw=1.2, mec='white', mew=0.5, label='No use among records with known use')
    ax.plot(g.year, 100 * g.N_plus_allnone_share_of_all, 'o-', color=NONE_C, ms=3.4, lw=1.2, mec='white', mew=0.5, label='No use or all-None, all records')
    ax.plot(g.year, 100 * g.allnone_share_of_all, '--', color=MUTED, lw=1.0, label='All-None records, share of all records')
    ax.set_title(nm, fontsize=8, loc='left', color=INK)
    ax.set_ylim(0, 100)
    ax.set_xticks(range(2015, 2025, 1))
    ax.set_xticklabels([str(y) if y % 2 == 1 else '' for y in range(2015, 2025)], fontsize=8)
axs[0].set_ylabel('Percent of discharges', fontsize=8, color=INK)
axs[0].legend(loc='upper left', bbox_to_anchor=(0, -0.12), ncol=3, frameon=False, fontsize=7.5, labelcolor=INK)
fig.subplots_adjust(bottom=0.28, wspace=0.08, left=0.08, right=0.99, top=0.9)
save(fig, 'ma_nj_trends')
print('figures written to', FD)
