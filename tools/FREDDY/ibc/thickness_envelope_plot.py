"""Plot captured thickness envelopes; no solver work in the display path."""
import math
import numpy as np
from .plot import style_axis, style_legend


def draw_envelopes(figure, result, panel_index, pol_index, angle_index, colors=None):
    """Draw one panel, or all in two columns with one legend; return the rows."""
    pi = max(0, pol_index)
    ai = angle_index - 1  # negative: all angles pooled
    panels = result['panels'] if panel_index == 0 else [result['panels'][panel_index - 1]]
    n = len(panels)
    columns = min(n, 2)
    rows = math.ceil(n/columns)
    freqs = result['frequencies_ghz']
    nominal = result['nominal_reflection_db'][pi]
    nom_lo, nom_hi = (nominal.min(axis=0), nominal.max(axis=0)) if ai < 0 else (nominal[ai],)*2
    text = colors['plot_text'] if colors else '#444444'
    marker = 'o' if len(freqs) == 1 else None
    shared = None
    for index, panel in enumerate(panels):
        ax = shared = figure.add_subplot(rows, columns, index + 1, sharex=shared, sharey=shared)
        if colors:
            style_axis(ax, colors)
        low = panel['min_db'][pi].min(axis=0) if ai < 0 else panel['min_db'][pi, ai]
        high = panel['max_db'][pi].max(axis=0) if ai < 0 else panel['max_db'][pi, ai]
        ax.fill_between(freqs, low, high, color='#529ce8', alpha=.22)
        ax.plot(freqs, high, color='#f4ad61', lw=1.3, marker=marker, label='Maximum')
        ax.plot(freqs, low, color='#59c6a1', lw=1.3, marker=marker, label='Minimum')
        if np.array_equal(nom_lo, nom_hi):
            ax.plot(freqs, nom_hi, '--', color=text, lw=1, marker=marker, label='Nominal')
        else:
            ax.fill_between(freqs, nom_lo, nom_hi, color=text, alpha=.10, label='Nominal, all angles')
            ax.plot(freqs, nom_lo, '--', color=text, lw=.8)
            ax.plot(freqs, nom_hi, '--', color=text, lw=.8)
        ax.axhline(result['target_db'], color=text, ls=':', lw=1, label='Reflection Target')
        label = panel['label']
        thickness = panel.get('thickness_values_in')
        if thickness:
            label = (label if len(label) <= 40 else label[:39] + '…') + (
                f' · {thickness[0]:.5g} in' if len(thickness) == 1 else f' · {thickness[0]:.5g}–{thickness[-1]:.5g} in')
        ax.set_title(label, fontsize=10)
        if index + columns >= n:
            ax.set_xlabel('Frequency (GHz)', fontsize=9)
        if index % columns == 0:
            ax.set_ylabel('PEC reflection (dB)', fontsize=9)
        ax.tick_params(labelsize=8)
        ax.grid(True, alpha=.2)
    style_legend(figure.legend(*figure.axes[0].get_legend_handles_labels(), loc='outside upper center', ncols=4,
                               fontsize=9, frameon=False), colors)
    return rows
