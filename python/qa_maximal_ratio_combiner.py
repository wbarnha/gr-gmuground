#!/usr/bin/env python3
#
# Copyright 2026 gr-gmuground contributors.
# SPDX-License-Identifier: GPL-3.0-or-later

import unittest

import numpy
from gnuradio import blocks, gr

from maximal_ratio_combiner import maximal_ratio_combiner


def combine(block, input1, input2):
    tb = gr.top_block()
    source1 = blocks.vector_source_c(input1)
    source2 = blocks.vector_source_c(input2)
    sink = blocks.vector_sink_c()
    tb.connect(source1, (block, 0))
    tb.connect(source2, (block, 1))
    tb.connect(block, sink)
    tb.run()
    return numpy.asarray(sink.data())


class TestMaximalRatioCombiner(unittest.TestCase):
    def test_complex_gains_and_unequal_noise(self):
        signal = numpy.array([1 + 2j, -3 + 0.5j, 0.2 - 0.1j], dtype=numpy.complex64)
        gain1, gain2 = 1 + 1j, -0.5 + 2j
        block = maximal_ratio_combiner(gain1, gain2, 0.25, 4)
        result = combine(block, gain1 * signal, gain2 * signal)
        numpy.testing.assert_allclose(result, signal, rtol=1e-6, atol=1e-6)

    def test_noise_weighting_and_diversity_gain(self):
        rng = numpy.random.default_rng(42)
        count = 100000
        noise1 = (rng.standard_normal(count) + 1j * rng.standard_normal(count)) / numpy.sqrt(2)
        noise2 = (rng.standard_normal(count) + 1j * rng.standard_normal(count)) / numpy.sqrt(2)
        gain1, gain2 = 1, 1j
        block = maximal_ratio_combiner(gain1, gain2, 1, 1)
        result = combine(block, gain1 + noise1, gain2 + noise2)
        noise_power = numpy.mean(numpy.abs(result - 1) ** 2)
        self.assertAlmostEqual(noise_power, 0.5, delta=0.01)

        block = maximal_ratio_combiner(gain1, gain2, 1, 4)
        result = combine(block, gain1 + noise1, gain2 + 2 * noise2)
        noise_power = numpy.mean(numpy.abs(result - 1) ** 2)
        self.assertAlmostEqual(noise_power, 0.8, delta=0.015)

    def test_recalibration_and_invalid_inputs(self):
        block = maximal_ratio_combiner()
        block.set_calibration(0, 2j, 1, 4)
        result = combine(block, [100 + 0j], [2j])
        numpy.testing.assert_allclose(result, [1], atol=1e-6)
        for calibration in (
            (0, 0, 1, 1),
            (1, 1, 0, 1),
            (1, 1, 1, -1),
            (complex(float("nan"), 0), 1, 1, 1),
            (1, 1, float("inf"), 1),
        ):
            with self.subTest(calibration=calibration):
                with self.assertRaises(ValueError):
                    block.set_calibration(*calibration)
        result = combine(block, [100 + 0j], [2j])
        numpy.testing.assert_allclose(result, [1], atol=1e-6)


if __name__ == "__main__":
    unittest.main()
