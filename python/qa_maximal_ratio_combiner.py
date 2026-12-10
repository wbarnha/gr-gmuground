#!/usr/bin/env python3
#
# Copyright 2026 gr-gmuground contributors.
# SPDX-License-Identifier: GPL-3.0-or-later

import math
import unittest

import numpy
from gnuradio import blocks, gr

from maximal_ratio_combiner import maximal_ratio_combiner


def combine(block, input1, input2, max_noutput_items=10000000):
    tb = gr.top_block()
    source1 = blocks.vector_source_c(input1)
    source2 = blocks.vector_source_c(input2)
    sink = blocks.vector_sink_c()
    tb.connect(source1, (block, 0))
    tb.connect(source2, (block, 1))
    tb.connect(block, sink)
    tb.run(max_noutput_items)
    return numpy.asarray(sink.data())


class TestMaximalRatioCombiner(unittest.TestCase):
    def test_matrix_reference_across_phase_gain_and_noise(self):
        rng = numpy.random.default_rng(20261207)
        input1 = (rng.standard_normal(257) + 1j * rng.standard_normal(257)).astype(numpy.complex64)
        input2 = (rng.standard_normal(257) + 1j * rng.standard_normal(257)).astype(numpy.complex64)
        samples = numpy.stack((input1, input2))

        for phase in (0, numpy.pi / 2, numpy.pi, -numpy.pi / 3):
            for amplitude, noise in ((0.1, 0.02), (1.0, 1.0), (3.0, 8.0)):
                gain = numpy.array([1.2 - 0.4j, amplitude * numpy.exp(1j * phase)])
                covariance = numpy.diag([0.3, noise])
                direction = numpy.linalg.solve(covariance, gain)
                expected = direction.conj() @ samples / numpy.vdot(gain, direction)
                with self.subTest(phase=phase, amplitude=amplitude, noise=noise):
                    result = combine(maximal_ratio_combiner(*gain, 0.3, noise), input1, input2)
                    numpy.testing.assert_allclose(result, expected, rtol=2e-6, atol=2e-6)

    def test_scheduler_chunking_preserves_each_sample(self):
        rng = numpy.random.default_rng(19)
        input1 = (rng.standard_normal(5003) + 1j * rng.standard_normal(5003)).astype(numpy.complex64)
        input2 = (rng.standard_normal(5003) + 1j * rng.standard_normal(5003)).astype(numpy.complex64)
        args = (0.7 + 0.3j, -0.5 + 0.8j, 0.4, 1.7)
        whole = combine(maximal_ratio_combiner(*args), input1, input2)
        chunked = combine(maximal_ratio_combiner(*args), input1, input2, max_noutput_items=64)
        self.assertEqual(len(chunked), len(input1))
        numpy.testing.assert_allclose(chunked, whole, rtol=1e-6, atol=1e-6)

    def test_dead_and_very_noisy_channel(self):
        input1 = numpy.array([1 + 2j, -3 + 0.5j], dtype=numpy.complex64)
        input2 = numpy.array([30 - 10j, -5 + 20j], dtype=numpy.complex64)
        dead = combine(maximal_ratio_combiner(2j, 0, 1, 1), input1, input2)
        numpy.testing.assert_allclose(dead, input1 / (2j), rtol=1e-6, atol=1e-6)
        noisy = combine(maximal_ratio_combiner(2j, 1, 1, 1e9), input1, input2)
        numpy.testing.assert_allclose(noisy, dead, rtol=1e-6, atol=1e-6)

    def test_bpsk_ber_matches_theoretical_diversity_gain(self):
        rng = numpy.random.default_rng(729)
        count = 200000
        signal = (2 * rng.integers(0, 2, count) - 1).astype(numpy.float32)
        gain1, gain2 = 1.0, 0.6j
        noise1 = (rng.standard_normal(count) + 1j * rng.standard_normal(count)) / numpy.sqrt(2)
        noise2 = (rng.standard_normal(count) + 1j * rng.standard_normal(count)) / numpy.sqrt(2)
        input1 = gain1 * signal + noise1
        input2 = gain2 * signal + noise2
        result = combine(maximal_ratio_combiner(gain1, gain2, 1, 1), input1, input2)

        combined_ber = numpy.mean((result.real >= 0) != (signal > 0))
        first_ber = numpy.mean((input1.real >= 0) != (signal > 0))
        second_ber = numpy.mean(((input2 / gain2).real >= 0) != (signal > 0))
        # Unit complex noise power gives BPSK BER = erfc(sqrt(SNR))/2.
        self.assertAlmostEqual(combined_ber, 0.5 * math.erfc(math.sqrt(1.36)), delta=0.003)
        self.assertAlmostEqual(first_ber, 0.5 * math.erfc(1), delta=0.003)
        self.assertAlmostEqual(second_ber, 0.5 * math.erfc(0.6), delta=0.003)
        self.assertLess(combined_ber, first_ber)
        self.assertLess(combined_ber, second_ber)

    def test_output_noise_power_matches_mrc_theory(self):
        rng = numpy.random.default_rng(815)
        count = 100000
        noise1 = (rng.standard_normal(count) + 1j * rng.standard_normal(count)) / numpy.sqrt(2)
        noise2 = (rng.standard_normal(count) + 1j * rng.standard_normal(count)) / numpy.sqrt(2)
        for gain1, gain2, power1, power2 in (
            (1 + 1j, 0.4 - 0.7j, 0.5, 2.0),
            (0.25j, 1.5 + 0.5j, 4.0, 0.2),
            (1.0, 0.0, 2.5, 0.1),
        ):
            expected = 1 / (abs(gain1) ** 2 / power1 + abs(gain2) ** 2 / power2)
            with self.subTest(gain1=gain1, gain2=gain2, power1=power1, power2=power2):
                result = combine(
                    maximal_ratio_combiner(gain1, gain2, power1, power2),
                    math.sqrt(power1) * noise1, math.sqrt(power2) * noise2,
                )
                measured = numpy.mean(numpy.abs(result) ** 2)
                self.assertAlmostEqual(measured / expected, 1, delta=0.02)

    def test_uncalibrated_phase_can_cancel_signal(self):
        signal = numpy.array([1 + 2j, -1 + 0.25j], dtype=numpy.complex64)
        block = maximal_ratio_combiner()
        uncalibrated = combine(block, signal, -signal)
        numpy.testing.assert_allclose(uncalibrated, 0, atol=1e-6)
        block.set_calibration(1, -1, 1, 1)
        calibrated = combine(block, signal, -signal)
        numpy.testing.assert_allclose(calibrated, signal, rtol=1e-6, atol=1e-6)

    def test_exact_complex_weights_for_independent_inputs(self):
        # h1=1+j, h2=2-j, n1=2, n2=5 give weights
        # (1-j)/4 and (2+j)/10 after unit-gain normalization.
        block = maximal_ratio_combiner(1 + 1j, 2 - 1j, 2, 5)
        result = combine(block, [1, 0, 1 + 2j], [0, 1, 3 - 1j])
        numpy.testing.assert_allclose(
            result, [0.25 - 0.25j, 0.2 + 0.1j, 1.45 + 0.35j],
            rtol=1e-6, atol=1e-6,
        )

    def test_opposite_phase_channels_combine_constructively(self):
        signal = [1 + 2j, -3 + 0.5j, 0.2 - 0.1j]
        block = maximal_ratio_combiner(1, -1, 1, 1)
        result = combine(block, signal, [-sample for sample in signal])
        numpy.testing.assert_allclose(result, signal, rtol=1e-6, atol=1e-6)

    def test_swapping_channels_and_scaling_noise_powers(self):
        input1 = [1 + 2j, -2 + 1j]
        input2 = [3 - 1j, 4 + 0.5j]
        baseline = combine(maximal_ratio_combiner(1 + 1j, 2 - 1j, 2, 5), input1, input2)
        swapped = combine(maximal_ratio_combiner(2 - 1j, 1 + 1j, 5, 2), input2, input1)
        scaled = combine(maximal_ratio_combiner(1 + 1j, 2 - 1j, 20, 50), input1, input2)
        numpy.testing.assert_allclose(swapped, baseline, rtol=1e-6, atol=1e-6)
        numpy.testing.assert_allclose(scaled, baseline, rtol=1e-6, atol=1e-6)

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
