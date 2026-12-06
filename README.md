# gr-gmuground
<p align="center">
  <img src=https://user-images.githubusercontent.com/25623043/75652038-193b8600-5c28-11ea-8f26-32cc496427ec.jpg>
</p>
Art produced and reused with permission from Jae Wook Choi.

Winner of the Outstanding ECE Senior Design Project Award for Spring 2020.

# Installation
The module requires [GNU Radio](https://github.com/gnuradio/gnuradio) 3.10 or later and CMake 3.16 or later. GNU Radio must be installed before building this Python-only module.

Build and install with:

```
git clone https://github.com/wbarnha/gr-gmuground.git
cd gr-gmuground
mkdir build
cd build
cmake ../
make
sudo make install
sudo ldconfig
```

Alternatively, run `./setup.sh` to build and install gr-gmuground. It does not install GNU Radio or the optional dependencies used by some application flowgraphs.

```
./setup.sh
```

Some application flowgraphs depend on additional GNU Radio OOT modules and SDR hardware drivers; install the dependencies for the flowgraphs you intend to use separately.

# Coherent channel combining

The Maximal Ratio Combiner combines two synchronized complex streams as
`(conj(h1)*x1/n1 + conj(h2)*x2/n2) / (abs(h1)**2/n1 + abs(h2)**2/n2)`.
Set `h1` and `h2` to the measured complex channel gains (including relative
phase) and `n1` and `n2` to the positive **linear** noise powers at the
combiner inputs. The default gains and noise powers are all 1; they assume
equal, in-phase channels and are not an automatic calibration. Update all
four values together with `set_calibration` when the channel changes. The
normalization gives unit gain for the calibrated signal.

The inputs must be sample-aligned and maintain a stable relative carrier
phase, normally using a shared clock/LO or separate synchronization and
tracking. Estimate gain and noise from a known pilot/preamble and a
signal-free interval, respectively. The weights assume independent noise;
correlated noise or interference requires covariance-based combining. The
legacy delay synchronizer uses an empirical integer-sample delay, not a
general delay estimator; calibrate it for the receiver and use fractional
delay correction if needed. Its output channels may swap when its channel
selector changes, so calibrate the gains and noise powers at the combiner
inputs. It now preserves each delayed channel's complex samples instead of
reconstructing one channel with the other's magnitude.

The `Maximal_Combining` and `Combine_select` hierarchical blocks expose
these calibration parameters. Recompile those hierarchies with GNU Radio
Companion after installing the module. The older selective and equal
combining paths have not been revised or validated as part of this change.
See [Brennan, Linear Diversity Combining Techniques](https://doi.org/10.1109/JRPROC.1959.287136)
and [Winters, Optimum Combining](https://doi.org/10.1109/T-VT.1984.24001).

# Operation

![](https://user-images.githubusercontent.com/25623043/77204143-7e1c2a80-6ac8-11ea-9cb5-ba63a1067d41.png)
To change the center frequency in real time, either double-click on the screen or enter the frequency in the upper-left corner. The center frequency is automatically shifted to process USB signals and decode these signals.

More information can be found in the Wiki.
There's a lot of missing documentation here, since I've unfortunately had to move on to other projects. If you want a long 112 page document containing everything, feel free to send me an email.
