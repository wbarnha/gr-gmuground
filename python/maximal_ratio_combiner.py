#!/usr/bin/env python3
#
# Copyright 2026 gr-gmuground contributors.
# SPDX-License-Identifier: GPL-3.0-or-later

import math

import numpy
from gnuradio import gr


class maximal_ratio_combiner(gr.sync_block):
    """Combine two synchronized complex streams using calibrated MRC weights."""

    def __init__(self, gain1=1.0, gain2=1.0, noise1=1.0, noise2=1.0):
        gr.sync_block.__init__(
            self,
            name="maximal_ratio_combiner",
            in_sig=[numpy.complex64, numpy.complex64],
            out_sig=[numpy.complex64],
        )
        self.set_calibration(gain1, gain2, noise1, noise2)

    def set_calibration(self, gain1, gain2, noise1, noise2):
        """Set complex channel gains and linear noise powers together."""
        gains = (complex(gain1), complex(gain2))
        noise = (float(noise1), float(noise2))
        if not all(math.isfinite(g.real) and math.isfinite(g.imag) for g in gains):
            raise ValueError("channel gains must be finite")
        if not all(math.isfinite(n) and n > 0 for n in noise):
            raise ValueError("noise powers must be finite and positive")

        weights = tuple(g.conjugate() / n for g, n in zip(gains, noise))
        normalization = sum((w * g).real for w, g in zip(weights, gains))
        if not math.isfinite(normalization) or normalization <= 0:
            raise ValueError("channel gains must yield a finite, nonzero response")
        self._weights = tuple(w / normalization for w in weights)

    def work(self, input_items, output_items):
        weight1, weight2 = self._weights
        output_items[0][:] = weight1 * input_items[0] + weight2 * input_items[1]
        return len(output_items[0])
