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

# Operation

![](https://user-images.githubusercontent.com/25623043/77204143-7e1c2a80-6ac8-11ea-9cb5-ba63a1067d41.png)
To change the center frequency in real time, either double-click on the screen or enter the frequency in the upper-left corner. The center frequency is automatically shifted to process USB signals and decode these signals.

More information can be found in the Wiki.
There's a lot of missing documentation here, since I've unfortunately had to move on to other projects. If you want a long 112 page document containing everything, feel free to send me an email.
