# pyDRTtools - Batch Run

This is a modified version of pyDRTtools with added batch run and import functionality. The original work was developed by Francesco Ciucci and Adeleke Maradesa from ciuccislab.

**Note:** This fork adds batch processing capabilities and improved import features to the original pyDRTtools. All core functionality and algorithms remain from the original work.

**Original Repository:** [ciuccislab/pyDRTtools](https://github.com/ciuccislab/pyDRTtools)

---

We are pleased to introduce the pyDRTtools, the python version of DRTtools for computing distribution relaxation times (DRT) from electrochemical impedance spectroscopy (EIS) data. 

**What is the pyDRTtools? Why would I want it?**

pyDRTtools is a Python GUI that analyzes EIS data via the DRT model. pyDRTtools includes:

- an intuitive GUI for computing DRT based on Tikhonov regularization

- several options for optimizing the estimation of the DRT

- a sampler that allows you to determine the credible intervals of your DRT
  
- an optimal selection of the regularization parameter

- Hilbert-transform subroutines that allow you to assess and score the quality of your data

Hopefully, by now you are inclined to think that this toolbox may be useful to the interpretation of your EIS data. If you are interested, you will find an explanation of the toolbox's capabilities it in the user's guide as well as in the references below.

## Distribution and Release Information

pyDRTtools is freely available under the MIT license from this site.

## Quick Start - macOS Application (Recommended)

For macOS users, we provide a standalone application that doesn't require Python installation.

### Download and Installation

1. **Download the macOS app:**
   - Go to the [Releases](https://github.com/Yscred1/pyDRTtools-batch-run/releases) page
   - Download `pyDRTtools-macOS.zip` from the latest release (v0.2.0 or later)

2. **Install the application:**
   - Extract the zip file
   - Move `pyDRTtools.app` to your Applications folder (or any location you prefer)
   - Double-click `pyDRTtools.app` to launch

3. **First Launch:**
   - On first launch, macOS may show a security warning
   - If this happens:
     - Right-click (or Control-click) the app
     - Select "Open"
     - Click "Open" in the security dialog
   - The app will remember this choice for future launches

### System Requirements (macOS App)

- macOS 10.13 (High Sierra) or later
- No additional dependencies required - everything is bundled in the app

### Using the macOS App

- **Launch the app:** Simply double-click `pyDRTtools.app`
- **Import data:** Use the Import or Batch Import buttons in the GUI
- **Batch processing:** Use the Batch Run feature to process multiple files at once
- **All features:** The app includes all functionality from the Python version, including batch run and improved import features

---

## Python Installation (Alternative)

If you prefer to install from source or need to customize the installation:

**System requirements**

To install and run pyDRTtools, you need: Python >= 3

**Installation details**

For details about the installation procedures, you can consult the user manual [manual](manual)

**Run the following on anaconda prompt:**
```
conda create --name DRT pip ipython pandas matplotlib scikit-learn spyder
conda activate DRT
pip install cvxopt PyQt5
pip install pyDRTtools
```
**ipython**
```
!launchGUI
```

## Batch processing multiple spectra

You can now process many impedance files without driving the GUI manually.  
Import `batch_run` from `pyDRTtools.runs` and point it to a folder or list of files:

```
from pyDRTtools.runs import batch_run

result = batch_run(
    sources="tutorial/data",
    run_type="simple",
    run_kwargs={"data_used": "Combined Re-Im Data"},
    save_gamma=True,
    output_dir="batch_results",
    summary_filename="summary.csv",
)

print(result["summary"])
print(result["failed"])
```

- `sources` accepts files or directories (CSV/TXT by default); use `glob_pattern` for custom filters.
- `run_type` can be `simple`, `bayesian`/`credit`, `bht`/`hilbert`, or `peak`.
- `save_gamma=True` stores each recovered DRT spectrum (`tau`, `gamma`) alongside the summary CSV.
- Returned dictionary contains the processed entries, a pandas summary, and any failures so you can handle them programmatically.

Prefer the GUI? Use the import panel to load a single file (Import) or many files at once (Batch Import). Every dataset appears as its own sheet above the plot canvas, and each sheet now contains live tables for both the raw/fitted EIS samples and the recovered DRT spectrum. Select the dataset you want to inspect by clicking its tab; the plotting shortcuts (including the new **All Plots** button) always reflect the active sheet. When you're ready to run fits in bulk, use the **Batch Run** row: pick *All datasets* or any specific sheet from the dropdown next to the button, then start the batch job with the same solver parameters used elsewhere in the GUI. Batch runs automatically refresh each sheet so you can review the updated DRT numbers without re-importing.

**How to cite this work?**

[1] Wan, T. H., Saccoccio, M., Chen, C., & Ciucci, F. (2015). Influence of the discretization methods on the distribution of relaxation times deconvolution: implementing radial basis functions with DRTtools. Electrochimica Acta, 184, 483-499.*

Link: https://doi.org/10.1016/j.electacta.2015.09.097

if you want to add more details about standard regularization methods for computing the regularization parameter used in ridge regression, you should also cite the following references:

[2] A. Maradesa, B. Py, T.H. Wan, M.B. Effat, F. Ciucci, Selecting the Regularization Parameter in the Distribution of Relaxation Times, Journal of the Electrochemical Society, 170 (2023) 030502.

Link: https://doi.org/10.1149/1945-7111/acbca4

if you are presenting the *Bayesian credible intervals* generated by the pyDRTtools in any of your academic works, you should cite the following references also:

[3] Ciucci, F., & Chen, C. (2015). Analysis of electrochemical impedance spectroscopy data using the distribution of relaxation times: A Bayesian and hierarchical Bayesian approach. Electrochimica Acta, 167, 439-454.

Link: https://doi.org/10.1016/j.electacta.2015.03.123

[4] Effat, M. B., & Ciucci, F. (2017). Bayesian and hierarchical Bayesian based regularization for deconvolving the distribution of relaxation times from electrochemical impedance spectroscopy data. Electrochimica Acta, 247, 1117-1129.

Link: https://doi.org/10.1016/j.electacta.2017.07.050

if you are using the pyDRTtools to compute the *Hilbert Transform*, you should cite:

[5] Liu, J., Wan, T. H., & Ciucci, F. (2020).A Bayesian view on the Hilbert transform and the Kramers-Kronig transform of electrochemical impedance data: Probabilistic estimates and quality scores. Electrochimica Acta, 357, 136864.

Link: https://doi.org/10.1016/j.electacta.2020.136864


# References:
1. Ciucci, F. (2020). The Gaussian process Hilbert transform (GP-HT): Testing the Consistency of electrochemical impedance spectroscopy data. Journal of The Electrochemical Society, 167, 12, 126503. [https://doi.org/10.1149/1945-7111/aba937](https://doi.org/10.1149/1945-7111/aba937)
2. Liu, J., Wan, T. H., & Ciucci, F. (2020).A Bayesian view on the Hilbert transform and the Kramers-Kronig transform of electrochemical impedance data: Probabilistic estimates and quality scores. Electrochimica Acta, 357, 136864. [https://doi.org/10.1016/j.electacta.2020.136864](https://doi.org/10.1016/j.electacta.2020.136864)
3. Ciucci, F. (2019). Modeling electrochemical impedance spectroscopy. Current Opinion in Electrochemistry, 13, 132-139. [doi.org/10.1016/j.coelec.2018.12.003](https://doi.org/10.1016/j.coelec.2018.12.003)
4. Saccoccio, M., Wan, T. H., Chen, C., & Ciucci, F. (2014). Optimal regularization in distribution of relaxation times applied to electrochemical impedance spectroscopy: ridge and lasso regression methods-a theoretical and experimental study. Electrochimica Acta, 147, 470-482. [doi.org/10.1016/j.electacta.2014.09.058](https://doi.org/10.1016/j.electacta.2014.09.058)
5. Wan, T. H., Saccoccio, M., Chen, C., & Ciucci, F. (2015). Influence of the discretization methods on the distribution of relaxation times deconvolution: implementing radial basis functions with DRTtools. Electrochimica Acta, 184, 483-499. [doi.org/10.1016/j.electacta.2015.09.097](https://doi.org/10.1016/j.electacta.2015.09.097)
6. Ciucci, F., & Chen, C. (2015). Analysis of electrochemical impedance spectroscopy data using the distribution of relaxation times: a Bayesian and hierarchical Bayesian approach. Electrochimica Acta, 167, 439-454. [doi.org/10.1016/j.electacta.2015.03.123](https://doi.org/10.1016/j.electacta.2015.03.123)
7. Effat, M. B., & Ciucci, F. (2017). Bayesian and hierarchical Bayesian based regularization for deconvolving the distribution of relaxation times from electrochemical impedance spectroscopy data. Electrochimica Acta, 247, 1117-1129. [doi.org/10.1016/j.electacta.2017.07.050](https://doi.org/10.1016/j.electacta.2017.07.050)
8. Liu, J., & Ciucci, F. (2019). The Gaussian process distribution of relaxation times: a machine learning tool for the analysis and prediction of electrochemical impedance spectroscopy data. Electrochimica Acta, 135316. [doi.org/10.1016/j.electacta.2019.135316](https://doi.org/10.1016/j.electacta.2019.135316)
9. Liu, J., & Ciucci, F. (2020). The deep-prior distribution of relaxation times. Journal of The Electrochemical Society, 167(2), 026506. [10.1149/1945-7111/ab631a](https://iopscience.iop.org/article/10.1149/1945-7111/ab631a/meta)
10. A. Maradesa, B. Py, T.H. Wan, M.B. Effat, F. Ciucci, Selecting the Regularization Parameter in the Distribution of Relaxation Times, Journal of the Electrochemical Society, 170 (2023) 030502.
Link: https://doi.org/10.1149/1945-7111/acbca4


**How to get support?**

Just write to francesco.ciucci@ust.hk or francesco.ciucci@uni-bayreuth.de
