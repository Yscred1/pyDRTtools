# -*- coding: utf-8 -*-
__authors__ = 'Francesco Ciucci, Baptiste Py, Ting Hei Wan, Adeleke Maradesa'

__date__ = '4th October 2024'

import sys
import csv
from pathlib import Path
import numpy as np
from numpy import log10, absolute, angle
from PyQt5 import QtGui, QtWidgets, QtCore
from PyQt5.QtWidgets import QFileDialog, QInputDialog, QMessageBox
from . import layout
#
from .runs import *
#
import matplotlib as mpl
mpl.use("Qt5Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas


class GUI(QtWidgets.QMainWindow):
    def __init__(self):
    
        # Initalize parent
        QtWidgets.QMainWindow.__init__(self)
        
        # Initalize GUI layout
        self.ui = layout.Ui_MainWindow()  # layout
        self.ui.setupUi(self)
       
        # setting data to be initially none
        self.data = None
        self.datasets = []
        self.active_dataset_index = -1
        self.NO_DATA_LABEL = 'No Data'
        self._placeholder_active = False
       
        # linking buttons with various functions
        # import button
        self.ui.import_button.clicked.connect(self.import_file)
        self.ui.batch_import_button.clicked.connect(self.batch_import_files)
        self.ui.batch_button.clicked.connect(self.batch_run_dialog)
        self.ui.induct_choice.currentIndexChanged.connect(self.inductance_callback) # activated when item change
        self.ui.dataset_tabs.clear()
        self._show_no_data_placeholder()
        self.ui.dataset_tabs.currentChanged.connect(self.dataset_tab_changed)
        self.ui.dataset_tabs.tabCloseRequested.connect(self.remove_dataset_tab)
        
        # show buttons
        self.ui.show_EIS.clicked.connect(lambda: self.plotting_callback('EIS_data'))
        self.ui.show_mag.clicked.connect(lambda: self.plotting_callback('Magnitude'))
        self.ui.show_phase.clicked.connect(lambda: self.plotting_callback('Phase'))
        self.ui.show_re.clicked.connect(lambda: self.plotting_callback('Re_data'))
        self.ui.show_im.clicked.connect(lambda: self.plotting_callback('Im_data'))
        self.ui.show_re_res.clicked.connect(lambda: self.plotting_callback('Re_residual'))
        self.ui.show_im_res.clicked.connect(lambda: self.plotting_callback('Im_residual'))
        self.ui.show_DRT.clicked.connect(lambda: self.plotting_callback('DRT_data'))
        self.ui.show_score.clicked.connect(lambda: self.plotting_callback('Score'))
        self.ui.show_all.clicked.connect(self.plot_all_callback)
        self._refresh_batch_selector()
        
        # run buttons
        self.ui.simple_run_button.clicked.connect(self.simple_run_callback)
        self.ui.bayesian_button.clicked.connect(self.bayesian_run_callback)
        self.ui.HT_button.clicked.connect(self.BHT_run_callback)
        self.ui.peak_decon_button.clicked.connect(self.peak_analysis_run_callback)
        
        # export result buttons
        self.ui.export_DRT_button.clicked.connect(self.export_DRT)
        self.ui.export_EIS_button.clicked.connect(self.export_EIS)
        self.ui.export_fig_button.clicked.connect(self.export_fig)
       
    def import_file(self):
        
        # file dialog pop up, the users can choose a csv or txt file
        path, ext = QFileDialog.getOpenFileName(None, "Please choose a file", "", "All Files (*);; CSV files (*.csv);; TXT files (*.txt)") 
        
        # return if there is no path or the file format is not correct
        if not (path.endswith('.csv') or path.endswith('.txt')):
            print('return')
            return
            
        self._load_path_as_dataset(path)
    
    def batch_import_files(self):
        paths, _ = QFileDialog.getOpenFileNames(
            None,
            "Choose multiple files",
            "",
            "All Files (*);; CSV files (*.csv);; TXT files (*.txt)"
        )
        for path in paths:
            self._load_path_as_dataset(path)
    
    def _load_path_as_dataset(self, path):
        if not path:
            return
        try:
            entry = EIS_object.from_file(path)
        except Exception as exc:
            QMessageBox.critical(self, "Import failed", f"Unable to load {path}.\nReason: {exc}")
            return
        label = Path(path).name
        entry.label = label
        entry.source_path = path
        self._add_dataset_entry(entry, label)
        self.statusBar().showMessage(f'Imported file: {path}', 3000)
    
    def _add_dataset_entry(self, entry, label):
        if self._placeholder_active:
            self.ui.dataset_tabs.clear()
            self._placeholder_active = False
            self.ui.dataset_tabs.setTabsClosable(True)
        dataset_widget = QtWidgets.QWidget()
        dataset_layout = QtWidgets.QVBoxLayout(dataset_widget)
        info_label = QtWidgets.QLabel()
        info_label.setWordWrap(True)
        tab_widget = QtWidgets.QTabWidget()
        data_table = QtWidgets.QTableWidget()
        data_table.setColumnCount(5)
        data_table.setHorizontalHeaderLabels(["Freq (Hz)", "Z' exp", "Z'' exp", "Z' fit", "Z'' fit"])
        data_table.horizontalHeader().setStretchLastSection(True)
        data_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        data_table.setSelectionMode(QtWidgets.QAbstractItemView.NoSelection)
        tab_widget.addTab(data_table, "EIS Table")
        drt_table = QtWidgets.QTableWidget()
        drt_table.setColumnCount(0)
        drt_table.horizontalHeader().setStretchLastSection(True)
        drt_table.setEditTriggers(QtWidgets.QAbstractItemView.NoEditTriggers)
        drt_table.setSelectionMode(QtWidgets.QAbstractItemView.NoSelection)
        tab_widget.addTab(drt_table, "DRT Table")
        dataset_layout.addWidget(info_label)
        dataset_layout.addWidget(tab_widget)
        dataset_meta = {
            'entry': entry,
            'label': label,
            'widget': dataset_widget,
            'info_label': info_label,
            'tab_widget': tab_widget,
            'data_table': data_table,
            'drt_table': drt_table,
            'path': getattr(entry, 'source_path', label)
        }
        self.datasets.append(dataset_meta)
        self.ui.dataset_tabs.addTab(dataset_widget, label)
        index = self.ui.dataset_tabs.count() - 1
        self.ui.dataset_tabs.setCurrentIndex(index)
        self._set_current_dataset(index)
        self._refresh_batch_selector()
        self._populate_dataset_view(dataset_meta)
    
    def dataset_tab_changed(self, index):
        if self._placeholder_active:
            return
        self._set_current_dataset(index)
    
    def remove_dataset_tab(self, index):
        if self._placeholder_active:
            return
        if index < 0 or index >= len(self.datasets):
            return
        self.ui.dataset_tabs.removeTab(index)
        del self.datasets[index]
        if not self.datasets:
            self.data = None
            self.active_dataset_index = -1
            self._show_no_data_placeholder()
            self._refresh_batch_selector()
            self._clear_plot()
        else:
            new_index = min(index, len(self.datasets) - 1)
            self.ui.dataset_tabs.setCurrentIndex(new_index)
            self._set_current_dataset(new_index)
    
    def _set_current_dataset(self, index):
        if index < 0 or index >= len(self.datasets):
            self.data = None
            self.active_dataset_index = -1
            self._refresh_batch_selector()
            return
        self.active_dataset_index = index
        self.data = self.datasets[index]['entry']
        if self.data.method == 'none':
            self.inductance_callback()
            return
        self._refresh_batch_selector()
        self._populate_dataset_view(self.datasets[index])
        self.plotting_callback('EIS_data')

    def _populate_dataset_view(self, dataset_meta):
        entry = dataset_meta['entry']
        info_lines = [
            f"Source: {dataset_meta['path']}",
            f"Points: {entry.freq.shape[0]}",
            f"Current method: {entry.method}"
        ]
        dataset_meta['info_label'].setText("\n".join(info_lines))
        self._fill_dataset_table(dataset_meta['data_table'], entry)
        self._fill_drt_table(dataset_meta['drt_table'], entry)

    def _fill_dataset_table(self, table, entry):
        freq = np.asarray(entry.freq).flatten()
        z_re = np.asarray(entry.Z_prime).flatten()
        z_im = np.asarray(entry.Z_double_prime).flatten()
        mu_re = np.asarray(getattr(entry, 'mu_Z_re', np.full_like(z_re, np.nan))).flatten()
        mu_im = np.asarray(getattr(entry, 'mu_Z_im', np.full_like(z_im, np.nan))).flatten()
        table.setRowCount(freq.shape[0])
        for i in range(freq.shape[0]):
            table.setItem(i, 0, QtWidgets.QTableWidgetItem(self._format_value(freq[i])))
            table.setItem(i, 1, QtWidgets.QTableWidgetItem(self._format_value(z_re[i])))
            table.setItem(i, 2, QtWidgets.QTableWidgetItem(self._format_value(z_im[i])))
            table.setItem(i, 3, QtWidgets.QTableWidgetItem(self._format_value(mu_re[i])))
            table.setItem(i, 4, QtWidgets.QTableWidgetItem(self._format_value(mu_im[i])))
        table.resizeColumnsToContents()

    def _fill_drt_table(self, table, entry):
        columns, rows = self._prepare_drt_rows(entry)
        table.clear()
        table.setColumnCount(len(columns))
        table.setHorizontalHeaderLabels(columns)
        table.setRowCount(len(rows))
        for r_idx, row in enumerate(rows):
            for c_idx, value in enumerate(row):
                table.setItem(r_idx, c_idx, QtWidgets.QTableWidgetItem(self._format_value(value)))
        table.resizeColumnsToContents()

    def _prepare_drt_rows(self, entry):
        if entry is None or not hasattr(entry, 'method') or entry.method == 'none':
            return ["Info"], [["Run a solver to view DRT data"]]
        tau = np.asarray(getattr(entry, 'out_tau_vec', []))
        if tau.size == 0:
            return ["Info"], [["No tau data available"]]
        method = entry.method
        if method == 'simple':
            gamma = np.asarray(entry.gamma).flatten()
            rows = list(zip(tau.flatten(), gamma))
            return ["tau (s)", "gamma (Ohm)"], rows
        if method == 'credit':
            rows = list(zip(
                tau.flatten(),
                np.asarray(entry.gamma).flatten(),
                np.asarray(entry.mean).flatten(),
                np.asarray(entry.upper_bound).flatten(),
                np.asarray(entry.lower_bound).flatten()
            ))
            return ["tau (s)", "MAP", "Mean", "Upper", "Lower"], rows
        if method == 'BHT':
            rows = list(zip(
                tau.flatten(),
                np.asarray(entry.mu_gamma_fine_re).flatten(),
                np.asarray(entry.mu_gamma_fine_im).flatten()
            ))
            return ["tau (s)", "gamma Re", "gamma Im"], rows
        if method == 'peak':
            rows = list(zip(tau.flatten(), np.asarray(entry.gamma).flatten()))
            return ["tau (s)", "gamma (Ohm)"], rows
        return ["tau (s)", "gamma (Ohm)"], list(zip(tau.flatten(), np.asarray(getattr(entry, 'gamma', [])).flatten()))

    @staticmethod
    def _format_value(value):
        if value is None:
            return ""
        if isinstance(value, str):
            return value
        try:
            if isinstance(value, (list, tuple)):
                return ", ".join(GUI._format_value(v) for v in value)
            numeric = float(value)
            if np.isnan(numeric):
                return ""
            return f"{numeric:.6g}"
        except (TypeError, ValueError):
            return str(value)

    def _update_current_dataset_view(self):
        if 0 <= self.active_dataset_index < len(self.datasets):
            self._populate_dataset_view(self.datasets[self.active_dataset_index])
    
    def _refresh_all_dataset_views(self):
        for dataset in self.datasets:
            self._populate_dataset_view(dataset)
    
    def _show_no_data_placeholder(self):
        self.ui.dataset_tabs.clear()
        self.ui.dataset_tabs.setTabsClosable(False)
        placeholder = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(placeholder)
        label = QtWidgets.QLabel(self.NO_DATA_LABEL)
        label.setAlignment(QtCore.Qt.AlignCenter)
        layout.addWidget(label)
        self.ui.dataset_tabs.addTab(placeholder, self.NO_DATA_LABEL)
        self.ui.dataset_tabs.setCurrentIndex(0)
        self._placeholder_active = True
        self._clear_plot()
    
    def _clear_plot(self):
        scene = QtWidgets.QGraphicsScene()
        self.ui.plot_panel.setScene(scene)
    
    def _refresh_batch_selector(self):
        combo = self.ui.batch_dataset_choice
        combo.blockSignals(True)
        combo.clear()
        if not self.datasets:
            combo.addItem("No data", None)
            combo.setEnabled(False)
        else:
            combo.setEnabled(True)
            combo.addItem("All datasets", "__ALL__")
            combo.addItem("Current dataset", "__CURRENT__")
            for idx, dataset in enumerate(self.datasets):
                combo.addItem(dataset['label'], idx)
            if self.active_dataset_index >= 0:
                combo.setCurrentIndex(2 + self.active_dataset_index)
            else:
                combo.setCurrentIndex(0)
        combo.blockSignals(False)
    
    def _get_selected_batch_entries(self):
        if not self.datasets:
            return []
        data = self.ui.batch_dataset_choice.currentData()
        if data == "__ALL__":
            return [dataset['entry'] for dataset in self.datasets]
        if data == "__CURRENT__":
            if self.active_dataset_index >= 0:
                return [self.datasets[self.active_dataset_index]['entry']]
            return []
        if isinstance(data, int) and 0 <= data < len(self.datasets):
            return [self.datasets[data]['entry']]
        return []
    
    def batch_run_dialog(self):
        
        selected_entries = self._get_selected_batch_entries()
        if not selected_entries:
            QMessageBox.warning(self, "Batch run", "Please import data and choose the target spectrum first.")
            return
        
        run_options = [
            ("Simple Run", "simple"),
            ("Bayesian Run", "bayesian"),
            ("Hilbert Transform", "bht"),
            ("Peak Analysis", "peak"),
        ]
        option_labels = [opt[0] for opt in run_options]
        run_label, ok = QInputDialog.getItem(self, "Batch solver", "Select solver:", option_labels, 0, False)
        if not ok:
            return
        run_key = dict(run_options)[run_label]
        
        try:
            run_kwargs = self._build_run_kwargs(run_key)
        except ValueError as exc:
            QMessageBox.warning(self, "Invalid parameter", str(exc))
            return
        
        output_dir = QFileDialog.getExistingDirectory(self, "Select output directory (optional)", "")
        if output_dir == "":
            output_dir = None
        
        save_gamma = QMessageBox.question(
            self,
            "Save gamma curves?",
            "Export tau-gamma CSV for each spectrum?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes,
        ) == QMessageBox.Yes
        
        summary_text, ok = QInputDialog.getText(
            self,
            "Summary CSV",
            "Summary filename (leave blank to skip):",
            text="summary.csv",
        )
        if not ok:
            summary_text = "summary.csv"
        summary_arg = summary_text.strip() or None
        
        try:
            result = batch_run(
                sources=selected_entries,
                run_type=run_key,
                run_kwargs=run_kwargs,
                output_dir=output_dir,
                save_gamma=save_gamma,
                summary_filename=summary_arg,
            )
        except Exception as exc:
            QMessageBox.critical(self, "Batch processing failed", str(exc))
            return
        
        summary_df = result.get('summary')
        if summary_df is None:
            n_success = 0
        else:
            try:
                n_success = len(summary_df)
            except TypeError:
                n_success = 0
        n_failed = len(result.get('failed', {}))
        message = f"Processed {n_success} file(s)."
        if n_failed:
            message += f"\nFailed: {n_failed} file(s)."
        self._refresh_all_dataset_views()
        self.statusBar().showMessage(message, 5000)
        QMessageBox.information(self, "Batch processing completed", message)
    
    def _safe_float(self, widget, label):
        try:
            return float(widget.text())
        except ValueError as exc:
            raise ValueError(f"{label} must be a number.") from exc
    
    def _safe_int(self, widget, label):
        try:
            return int(float(widget.text()))
        except ValueError as exc:
            raise ValueError(f"{label} must be an integer.") from exc
    
    def _collect_simple_kwargs(self):
        return {
            'rbf_type': str(self.ui.discre_choice.currentText()),
            'data_used': str(self.ui.data_used_choice.currentText()),
            'induct_used': int(self.ui.induct_choice.currentIndex()),
            'der_used': str(self.ui.der_choice.currentText()),
            'cv_type': str(self.ui.lambda_choice.currentText()),
            'reg_param': self._safe_float(self.ui.reg_param_entry, "Regularization parameter"),
            'shape_control': str(self.ui.shape_control_choice.currentText()),
            'coeff': self._safe_float(self.ui.FWHM_entry, "FWHM control"),
        }
    
    def _collect_bht_kwargs(self):
        return {
            'rbf_type': str(self.ui.discre_choice.currentText()),
            'der_used': str(self.ui.der_choice.currentText()),
            'shape_control': str(self.ui.shape_control_choice.currentText()),
            'coeff': self._safe_float(self.ui.FWHM_entry, "FWHM control"),
        }
    
    def _build_run_kwargs(self, run_key):
        if run_key == 'simple':
            return self._collect_simple_kwargs()
        if run_key in ('bayesian', 'credit'):
            kwargs = self._collect_simple_kwargs()
            kwargs['NMC_sample'] = self._safe_int(self.ui.sample_no_entry, "Number of samples")
            return kwargs
        if run_key == 'peak':
            kwargs = self._collect_simple_kwargs()
            kwargs['peak_method'] = str(self.ui.peak_method_choice.currentText())
            kwargs['N_peaks'] = self._safe_int(self.ui.peak_num_entry, "Number of peaks")
            return kwargs
        if run_key in ('bht', 'hilbert'):
            return self._collect_bht_kwargs()
        return {}
    
    def inductance_callback(self): 
        
        if self.data is None:
            return
        
        elif self.ui.induct_choice.currentIndex() == 2: # discard inductive data
            self.data.freq = self.data.freq[-self.data.Z_double_prime>0]
            self.data.Z_prime = self.data.Z_prime[-self.data.Z_double_prime>0]
            self.data.Z_double_prime = self.data.Z_double_prime[-self.data.Z_double_prime>0]
            self.data.Z_exp = self.data.Z_prime + self.data.Z_double_prime*1j
            
        else: # use original data otherwise
            self.data.freq = self.data.freq_0
            self.data.Z_prime = self.data.Z_prime_0
            self.data.Z_double_prime = self.data.Z_double_prime_0
            self.data.Z_exp = self.data.Z_exp_0
        
        self.data.tau = 1/self.data.freq # we assume that the collocation points are equal to 1/freq as default
        self.data.tau_fine  = np.logspace(log10(self.data.tau.min())-0.5,log10(self.data.tau.max())+0.5,10*self.data.freq.shape[0])
        self.data.method = 'none'
        
        self.plotting_callback('EIS_data')
        self._update_current_dataset_view()
    
    def simple_run_callback(self): # callback for simple ridge regularization
        
        if self.data is None:
            return
        
        # we first read the parameters chosen by the users
        rbf_type = str(self.ui.discre_choice.currentText())
        data_used = str(self.ui.data_used_choice.currentText())
        induct_used = int(self.ui.induct_choice.currentIndex())
        der_used = str(self.ui.der_choice.currentText())
        cv_type = str(self.ui.lambda_choice.currentText())
        reg_param = float(self.ui.reg_param_entry.text())
        shape_control = str(self.ui.shape_control_choice.currentText())
        coeff = float(self.ui.FWHM_entry.text())
        
        # we perform the computation
        self.data = simple_run(self.data, rbf_type = rbf_type, data_used = data_used, induct_used = induct_used,
                                der_used = der_used, cv_type = cv_type, reg_param = reg_param, shape_control = shape_control, coeff = coeff)
        
        entry = self.data
        # optimally select the regularization level
        if cv_type == 'custom':
            entry.lambda_value = reg_param
        else:
            entry.lambda_value = basics.optimal_lambda(entry.A_re, entry.A_im, entry.b_re, entry.b_im, entry.M, data_used, induct_used, -3, cv_type)

        # Update the QLineEdit with the computed regularization parameter
        self.ui.reg_param_entry_2.setText(str(entry.lambda_value))

        self.plotting_callback('DRT_data')
        self._update_current_dataset_view()

    def bayesian_run_callback(self): # callback for Bayesian regularization
        
        if self.data is None:
            return
        
        # we first read the parameters chosen by the users
        rbf_type = str(self.ui.discre_choice.currentText())
        data_used = str(self.ui.data_used_choice.currentText())
        induct_used = int(self.ui.induct_choice.currentIndex())
        der_used = str(self.ui.der_choice.currentText())
        cv_type = str(self.ui.lambda_choice.currentText())
        reg_param = float(self.ui.reg_param_entry.text())
        shape_control = str(self.ui.shape_control_choice.currentText())
        coeff = float(self.ui.FWHM_entry.text())
        sample_number = int(self.ui.sample_no_entry.text())
        
        # we perform the computation
        self.data = Bayesian_run(self.data, rbf_type = rbf_type, data_used = data_used, induct_used = induct_used, 
                                 der_used = der_used, cv_type = cv_type, reg_param = reg_param, shape_control = shape_control,
                                 coeff = coeff, NMC_sample = sample_number)        
        self.plotting_callback('DRT_data')
        self._update_current_dataset_view()
        
    def BHT_run_callback(self): # callback for Hilbert transform run
        
        if self.data is None:
            return
        
        # we first read the parameters chosen by the users
        rbf_type = str(self.ui.discre_choice.currentText())
        der_used = str(self.ui.der_choice.currentText())
        shape_control = str(self.ui.shape_control_choice.currentText())
        coeff = float(self.ui.FWHM_entry.text()) 
        
        # we perform the computation
        self.data = BHT_run(self.data, rbf_type, der_used, shape_control, coeff)
        ##
        self.plotting_callback('DRT_data')
        self._update_current_dataset_view()
    
    def peak_analysis_run_callback(self): # callback for peak analysis
        
        if self.data is None:
            return
        
        # we first read the parameters chosen by the users
        rbf_type = str(self.ui.discre_choice.currentText())
        data_used = str(self.ui.data_used_choice.currentText())
        induct_used = int(self.ui.induct_choice.currentIndex())
        der_used = str(self.ui.der_choice.currentText())
        cv_type = str(self.ui.lambda_choice.currentText())
        reg_param = float(self.ui.reg_param_entry.text())
        shape_control = str(self.ui.shape_control_choice.currentText())
        coeff = float(self.ui.FWHM_entry.text())
        peak_method = str(self.ui.peak_method_choice.currentText())
        N_peaks = float(self.ui.peak_num_entry.text())
        
        # we perform the computation
        self.data = peak_analysis(self.data,rbf_type = rbf_type, data_used = data_used, induct_used = induct_used, 
                        der_used = der_used, cv_type = cv_type, reg_param = reg_param, shape_control = shape_control, coeff = coeff, peak_method=peak_method, N_peaks=N_peaks)
        self.plotting_callback('DRT_data')
        self._update_current_dataset_view()
        
    def plotting_callback(self, plot_to_show):
        
        # not plotting if no data has been imported
        if self.data == None:
            self._clear_plot()
            return
        
        # initalize the figure object
        fig = Figure_Canvas()
        
        # rendering the figure object on to the gui
        fig_to_plot = getattr(fig,plot_to_show)
        fig_to_plot(self.data)
        graphicscene = QtWidgets.QGraphicsScene(20, 25, 650, 610)
        graphicscene.addWidget(fig)
        self.ui.plot_panel.setScene(graphicscene)
        self.ui.plot_panel.show()

    def plot_all_callback(self):
        
        if self.data is None:
            QMessageBox.information(self, "All plots", "Please import and select a dataset first.")
            return
        
        fig = Figure_AllCanvas()
        fig.plot_all(self.data)
        graphicscene = QtWidgets.QGraphicsScene(20, 25, 650, 610)
        graphicscene.addWidget(fig)
        self.ui.plot_panel.setScene(graphicscene)
        self.ui.plot_panel.show()

    
    def export_DRT(self): # callback for exporting the DRT results
        
        # return None if the users have not conducted any computation
        if self.data == None:
            return
        
        # select path to save the results
        path, ext = QFileDialog.getSaveFileName(None, "Please directory to save the DRT result", 
                                                "", "CSV files (*.csv);; TXT files (*.txt)")

        if path == "":  # Check if the path is empty
            return  # Exit the function if no path is selected
            
        if self.data.method == 'simple':
            with open(path, 'w', newline='') as save_file:
                writer = csv.writer(save_file)
                
                # first save L and R
                writer.writerow(['L', self.data.L])
                writer.writerow(['R', self.data.R])
                writer.writerow(['tau','gamma'])
                
                # after that, save tau and gamma
                for n in range(self.data.out_tau_vec.shape[0]):
                    writer.writerow([self.data.out_tau_vec[n], self.data.gamma[n]])
            
        elif self.data.method == 'credit':
            with open(path, 'w', newline='') as save_file:
                writer = csv.writer(save_file)
                
                # first save L and R
                writer.writerow(['L', self.data.L])
                writer.writerow(['R', self.data.R])
                writer.writerow(['tau','MAP','Mean','Upperbound','Lowerbound'])
                
                # after that, save tau, gamma, mean, upper bound, and lower bound
                for n in range(self.data.out_tau_vec.shape[0]):
                    writer.writerow([self.data.out_tau_vec[n], self.data.gamma[n],
                                    self.data.mean[n], self.data.upper_bound[n], 
                                    self.data.lower_bound[n]] )
                        
        elif self.data.method == 'BHT':
            with open(path, 'w', newline='') as save_file:
                writer = csv.writer(save_file)
                
                # first save L and R
                writer.writerow(['L', self.data.mu_L_0])
                writer.writerow(['R', self.data.mu_R_inf])
                writer.writerow(['tau','gamma_Re','gamma_Im'])
                
                # after that, save tau, gamma_re, and gamma_im 
                for n in range(self.data.out_tau_vec.shape[0]):
                    writer.writerow([self.data.out_tau_vec[n], 
                                     self.data.mu_gamma_fine_re[n],
                                     self.data.mu_gamma_fine_im[n]])
        # Check if data_frame exists, and save it as a separate CSV file            
        if hasattr(self.data, 'df'):
            df_path = path.replace('.csv', '_peaks.csv')
            self.data.df.to_csv(df_path, index=False)
            print(f"Peaks data saved as: {df_path}")

     
    def export_EIS(self): # callback for exporting the EIS fitting results
        
        # return None if the users have not conducted any computation
        if self.data == None:
            return
        
        # select path to save the result
        path, ext = QFileDialog.getSaveFileName(None, "Please directory to save the EIS fitting result", 
                                                "", "CSV files (*.csv);; TXT files (*.txt)")
        if path == "": # Check if the path is empty
            return # Exitthe function if no path is selected 
                        
        if self.data.method == 'BHT': # save result for BHT
            with open(path, 'w', newline='') as save_file:
                writer = csv.writer(save_file)
                writer.writerow(['s_res_re', self.data.out_scores['s_res_re'][0],
                                  self.data.out_scores['s_res_re'][1],
                                  self.data.out_scores['s_res_re'][2]])
                writer.writerow(['s_res_im', self.data.out_scores['s_res_im'][0],
                                  self.data.out_scores['s_res_im'][1],
                                  self.data.out_scores['s_res_im'][2]])
                writer.writerow(['s_mu_re', self.data.out_scores['s_mu_re']])
                writer.writerow(['s_mu_im', self.data.out_scores['s_mu_im']])
                writer.writerow(['s_HD_re', self.data.out_scores['s_HD_re']])
                writer.writerow(['s_HD_im', self.data.out_scores['s_HD_im']])
                writer.writerow(['s_JSD_re', self.data.out_scores['s_JSD_re']])
                writer.writerow(['s_JSD_im', self.data.out_scores['s_JSD_im']])
                writer.writerow(['freq', 'mu_Z_re','mu_Z_im','mu_H_re','mu_H_im',
                                 'Z_H_re_band','Z_H_im_band','Z_H_re_res','Z_H_im_res'])
                # save frequency, the fitted impedance and the residual
                for n in range(self.data.freq.shape[0]):
                    writer.writerow([self.data.freq[n], self.data.mu_Z_re[n],
                                     self.data.mu_Z_im[n], self.data.mu_Z_H_im_agm[n],
                                     self.data.band_re_agm[n], self.data.band_im_agm[n],
                                     self.data.res_H_re[n], self.data.res_H_im[n]])
                
        else: # save result for simple and bayesian run
            with open(path, 'w', newline='') as save_file:
                writer = csv.writer(save_file)
                writer.writerow(['freq','mu_Z_re','mu_Z_im','Z_re_res','Z_im_res'])
                # save frequency, the fitted impedance and the residual
                for n in range(self.data.freq.shape[0]):
                    writer.writerow([self.data.freq[n], self.data.mu_Z_re[n],
                                     self.data.mu_Z_im[n], self.data.res_re[n],
                                     self.data.res_im[n]])
    
    def export_fig(self): # export the figures as png
        
        # return if users have not conducted any computation
        if self.data == None:
            return
        
        file_choices = "PNG (*.png)"        
        path, ext = QFileDialog.getSaveFileName(self,'Save file', '', file_choices)
        
        pixmap = QtGui.QPixmap(self.ui.plot_panel.viewport().size())
        self.ui.plot_panel.viewport().render(pixmap)
        pixmap.save(path)
        
        if path:
            self.statusBar().showMessage('Saved to %s' % path, 1000)
            

class Figure_Canvas(FigureCanvas):
    
    def __init__(self, parent=None, width=7.5, height=6.5, dpi=100): # create Figure under matplotlib.pyplot
        
        # deactivate the popping of another figure panel
        plt.ioff()
        
        # plt.rc('text', usetex=True)
        plt.rc('font', family='serif', size = 20)
        plt.rc('xtick', labelsize = 15)
        plt.rc('ytick', labelsize = 15)
        fig = plt.figure(figsize=(width, height), dpi=dpi) 
        
        # initalizing parent
        FigureCanvas.__init__(self, fig) 
        self.setParent(parent)
        self.axes = fig.add_subplot(111) # using add_subplot method
        fig.tight_layout()
        fig.subplots_adjust(left=0.14, bottom=0.13, right=0.9, top=0.9)
        
    def EIS_data(self, entry): # plot the data
        
        if entry.method == 'BHT': # for BHT run
            self.axes.plot(entry.mu_Z_re, -entry.mu_Z_im, 
                           'k', label = '$Z_\mu$(Regressed)', linewidth=3)
            self.axes.plot(entry.mu_Z_H_re_agm, -entry.mu_Z_H_im_agm, 
                           'b', label = '$Z_H$(Hilbert transform)', linewidth=3)
            self.axes.plot(entry.Z_prime, -entry.Z_double_prime, 'or')
            self.axes.legend(frameon = False, fontsize = 15, loc = 'upper left')
            
        elif entry.method != 'none': # for simple or Bayesian run
            self.axes.plot(entry.mu_Z_re, -entry.mu_Z_im, 'k', linewidth=2)
            self.axes.plot(entry.Z_prime, -entry.Z_double_prime, 'or')
        
        else: # no computation of the imported data yet
            self.axes.plot(entry.Z_prime, -entry.Z_double_prime, 'or')
        
        self.axes.set_xlabel('$Z^{\prime}/\Omega$')
        self.axes.set_ylabel('-$Z^{\prime \prime}/\Omega$')
        self.axes.ticklabel_format(axis="both", style="sci", scilimits=(0,0))
        self.axes.axis('equal')

    def Magnitude(self, entry): # plot the magnitude
        
        if entry.method == 'BHT': # for BHT run
            self.axes.semilogx(entry.freq, absolute(entry.mu_Z_re+1j*entry.mu_Z_im), 
                               'k', label = '$Z_\mu$(Regressed)', linewidth=2)
            self.axes.semilogx(entry.freq, absolute(entry.mu_Z_H_re_agm+1j*entry.mu_Z_H_im_agm),
                               'b', label = '$Z_H$(Hilbert transform)', linewidth=2)
            self.axes.semilogx(entry.freq, absolute(entry.Z_exp), 'or')
            self.axes.legend(frameon = False, fontsize = 15, loc = 'upper left')
            
        elif entry.method != 'none': # for simple or Bayesian run
            self.axes.semilogx(entry.freq, absolute(entry.mu_Z_re+1j*entry.mu_Z_im), 'k', linewidth=3)
            self.axes.semilogx(entry.freq, absolute(entry.Z_exp), 'or')
            
        else: # no computation of the imported data yet
            self.axes.semilogx(entry.freq, absolute(entry.Z_exp), 'or')
        
        self.axes.set_xlim([min(entry.freq), max(entry.freq)])    
        self.axes.set_xlabel('$f/Hz$')
        self.axes.set_ylabel('$|Z|/\Omega$')
        
    def Phase(self, entry): # plot the phase
        
        if entry.method == 'BHT': # for BHT run
            self.axes.semilogx(entry.freq, angle(entry.mu_Z_re+1j*entry.mu_Z_im, deg = True),
                               'k', label = '$Z_\mu$(Regressed)', linewidth=2)
            self.axes.semilogx(entry.freq, angle(entry.mu_Z_H_re_agm+1j*entry.mu_Z_H_im_agm, deg = True),
                               'b', label = '$Z_H$(Hilbert transform)', linewidth=2)
            self.axes.semilogx(entry.freq, angle(entry.Z_exp, deg = True), 'or')
            self.axes.legend(frameon = False, fontsize = 15, loc = 'upper left')
        
        elif entry.method != 'none': # for simple or Bayesian run
            self.axes.semilogx(entry.freq, angle(entry.mu_Z_re+1j*entry.mu_Z_im, deg = True), 'k', linewidth=3)
            self.axes.semilogx(entry.freq, angle(entry.Z_exp, deg = True), 'or')
            
        else: # no computation of the imported data yet
            self.axes.semilogx(entry.freq, angle(entry.Z_exp, deg = True), 'or')
        
        self.axes.set_xlim([min(entry.freq), max(entry.freq)])    
        self.axes.set_xlabel('$f/Hz$')
        self.axes.set_ylabel('$angle/^\circ$')
        
    def Re_data(self, entry): # plot the real part
        
        if entry.method == 'BHT': # for BHT run
            self.axes.fill_between(entry.freq, entry.mu_Z_H_re_agm-3*entry.band_re_agm, entry.mu_Z_H_re_agm+3*entry.band_re_agm,  facecolor='lightgrey')
            self.axes.semilogx(entry.freq, entry.mu_Z_re, 'k', label = '$Z_\mu$(Regressed)', linewidth=3)
            self.axes.semilogx(entry.freq, entry.mu_Z_H_re_agm, 'b', label = '$Z_H$(Hilbert transform)', linewidth=3)
            self.axes.semilogx(entry.freq, entry.Z_prime, 'or')
            self.axes.legend(frameon = False, fontsize = 15, loc = 'upper left')
        
        elif entry.method != 'none': # for simple or Bayesian run
            self.axes.semilogx(entry.freq, entry.mu_Z_re, 'k', linewidth=3)
            self.axes.semilogx(entry.freq, entry.Z_prime, 'or')
            
        else: # no computation of the imported data yet
            self.axes.semilogx(entry.freq, entry.Z_prime, 'or')
        
        self.axes.set_xlim([min(entry.freq), max(entry.freq)])    
        self.axes.set_xlabel('$f/Hz$')
        self.axes.set_ylabel('$Z^{\prime}/\Omega$')
        
    def Im_data(self, entry): # plot of the imaginary part
        
        if entry.method == 'BHT': # for BHT run
            self.axes.fill_between(entry.freq, -entry.mu_Z_H_im_agm-3*entry.band_im_agm, -entry.mu_Z_H_im_agm+3*entry.band_im_agm,  facecolor='lightgrey')
            self.axes.semilogx(entry.freq, -entry.mu_Z_im, 'k', label = '$Z_\mu$(Regressed)', linewidth=3)
            self.axes.semilogx(entry.freq, -entry.mu_Z_H_im_agm, 'b', label = '$Z_H$(Hilbert transform)', linewidth=3)
            self.axes.semilogx(entry.freq, -entry.Z_double_prime, 'or')
            self.axes.legend(frameon = False, fontsize = 15, loc = 'upper left')
            
        elif entry.method != 'none':# for simple or bayesian run
            self.axes.semilogx(entry.freq, -entry.mu_Z_im, 'k')
            self.axes.semilogx(entry.freq, -entry.Z_double_prime, 'or')
        
        else: # no computation of the imported data yet
            self.axes.semilogx(entry.freq, -entry.Z_double_prime, 'or')
        
        self.axes.set_xlim([min(entry.freq), max(entry.freq)])    
        self.axes.set_xlabel('$f/Hz$')
        self.axes.set_ylabel('-$Z^{\prime \prime}/\Omega$')
        
    def Re_residual(self, entry): # plot the residuals of the real part of the impedance
        
        if entry.method == 'none' : # or str(entry.ui.data_used_choice.currentText()) == 'Im Data':
            return
        
        elif entry.method == 'BHT': # for BHT run
            self.axes.fill_between(entry.freq, -3*entry.band_re_agm, 3*entry.band_re_agm,  facecolor='lightgrey')
            self.axes.semilogx(entry.freq, entry.res_H_re, 'or')
            self.axes.set_xlabel('$f/Hz$')
            self.axes.set_ylabel('$R_{\infty}+Z^{\prime}_{H}-Z^{\prime}_{exp}/\Omega$')
            y_max = max(3*entry.band_re_agm)
        
        else: # for simple or Bayesian run
            self.axes.semilogx(entry.freq, entry.res_re, 'or')
            self.axes.set_xlabel('$f/Hz$')
            self.axes.set_ylabel('$Z^{\prime}_{DRT}-Z^{\prime}_{exp}/\Omega$')
            y_max = max(absolute(entry.res_re))
        
        self.axes.set_xlim([min(entry.freq), max(entry.freq)])    
        self.axes.set_ylim([-1.1*y_max, 1.1*y_max])
        self.axes.ticklabel_format(axis= 'y', style="sci", scilimits=(0,0))
          
    def Im_residual(self, entry): # plot the residuals of the imaginary part of the impedance
        
        if entry.method == 'none' : # or str(entry.ui.data_used_choice.currentText()) == 'Re Data':
            return
        
        elif entry.method == 'BHT': # for BHT run
            self.axes.fill_between(entry.freq, -3*entry.band_im_agm, 3*entry.band_im_agm,  facecolor='lightgrey')
            self.axes.semilogx(entry.freq, entry.res_H_im, 'or')
            self.axes.set_xlabel('$f/Hz$')
            self.axes.set_ylabel('$\omega L_0+Z^{\prime \prime}_{H}-Z^{\prime\prime}_{exp}/\Omega$')
            y_max = max(3*entry.band_im_agm)
            
        else: # for simple or Bayesian run
            self.axes.semilogx(entry.freq, entry.res_im, 'or')
            self.axes.set_xlabel('$f/Hz$')
            self.axes.set_ylabel('$Z^{\prime \prime}_{DRT}-Z^{\prime \prime}_{exp}/\Omega$')
            y_max = max(absolute(entry.res_im))
            
        self.axes.set_xlim([min(entry.freq), max(entry.freq)])    
        self.axes.set_ylim([-1.1*y_max, 1.1*y_max])
        self.axes.ticklabel_format(axis = 'y', style="sci", scilimits=(0,0))
        
    def DRT_data(self, entry): # plot the DRT
        
        if entry.method == 'none':
            return
        
        elif entry.method == 'simple':
            self.axes.semilogx(entry.out_tau_vec, entry.gamma, 'k', linewidth=3)
            y_min = 0
            y_max = max(entry.gamma)
            
        elif entry.method == 'credit':
            self.axes.fill_between(entry.out_tau_vec, entry.lower_bound, entry.upper_bound,  facecolor='lightgrey')
            self.axes.semilogx(entry.out_tau_vec, entry.gamma, color='black', label='MAP', linewidth=3)
            self.axes.semilogx(entry.out_tau_vec, entry.mean, color='blue', label='mean', linewidth=3)
            self.axes.semilogx(entry.out_tau_vec, entry.lower_bound, color='black')
            self.axes.semilogx(entry.out_tau_vec, entry.upper_bound, color='black')
            self.axes.legend(frameon = False, fontsize = 15)
            y_min = 0
            y_max = max(entry.upper_bound)
            
        elif entry.method == 'BHT':
            self.axes.semilogx(entry.out_tau_vec, entry.mu_gamma_fine_re, 'b', linewidth = 3, label = '$Mean Re$')
            self.axes.semilogx(entry.out_tau_vec, entry.mu_gamma_fine_im, 'k', linewidth = 3, label = '$Mean Im$')
            y_min = min(np.concatenate((entry.mu_gamma_fine_re,entry.mu_gamma_fine_im)))
            y_max = max(np.concatenate((entry.mu_gamma_fine_re,entry.mu_gamma_fine_im)))
            
        elif entry.method == 'peak':
            
            self.axes.semilogx(entry.out_tau_vec, entry.gamma, color='black', linewidth=3)
            color = ['red', 'green', 'cyan', 'yellow', 'orange', 'blue', 'grey', 'brown', 'coral', 'darkblue', 'darkgreen', 'gold']
            
            if len(entry.out_gamma_fit)==entry.N_peaks: # separate fit of the peaks
                for i in range(entry.N_peaks):
                    self.axes.semilogx(entry.out_tau_vec, entry.out_gamma_fit[i], color=color[i], linewidth=3)
            
            else: # combine fit of the DRT peaks
                self.axes.semilogx(entry.out_tau_vec, entry.out_gamma_fit, color = 'green', linewidth=3)
            y_min = 0
            y_max = max(entry.gamma)
        
        self.axes.set_xlabel(r'$\tau/s$')
        self.axes.set_ylabel(r'$\gamma( \tau)/\Omega$')
        self.axes.set_ylim([y_min, 1.1*y_max])
        self.axes.set_xlim([min(entry.out_tau_vec), max(entry.out_tau_vec)])
    
    def Score(self, entry): # plot the EIS score
        
        if entry.method != 'BHT':
            return
        
        else: # for BHT method
            Re_part = np.array([entry.out_scores['s_res_re'][0], entry.out_scores['s_res_re'][1], entry.out_scores['s_res_re'][2],
                       entry.out_scores['s_mu_re'], entry.out_scores['s_HD_re'], entry.out_scores['s_JSD_re']])
            Im_part = np.array([entry.out_scores['s_res_im'][0], entry.out_scores['s_res_im'][1], entry.out_scores['s_res_im'][2],
                       entry.out_scores['s_mu_im'], entry.out_scores['s_HD_im'], entry.out_scores['s_JSD_im']])
            x = np.arange(6)  # the label locations
            width = 0.35  # the width of the bars
            
            self.axes.bar(x - width/2, Re_part*100, width, label='Re part', color = 'blue')
            self.axes.bar(x + width/2, Im_part*100, width, label='Im part', color = 'black')
            self.axes.plot([-0.5,5.5], [100,100], '--k')
            
            self.axes.legend(frameon = False, fontsize = 15)
            self.axes.set_ylim([0, 125])
            self.axes.set_xlim([-0.5, 5.5])
            self.axes.set_xticks(x) 
            self.axes.set_xticklabels((r'$s_{1\sigma}$', r'$s_{2\sigma}$', r'$s_{3\sigma}$', r'$s_{\mu}$', r'$s_{\rm HD}$', r'$s_{\rm JSD}$'))
            self.axes.set_yticks([0,50,100]) 
            self.axes.set_ylabel(r'$\rm Scores (\%)$')
            

class Figure_AllCanvas(FigureCanvas):
    
    def __init__(self, parent=None, width=9, height=9, dpi=100):
        plt.ioff()
        fig, axes = plt.subplots(3, 3, figsize=(width, height), dpi=dpi)
        FigureCanvas.__init__(self, fig)
        self.setParent(parent)
        self.axes = axes
        fig.tight_layout(pad=3.0)
    
    def plot_all(self, entry):
        for ax in self.axes.flatten():
            ax.cla()
        self._plot_eis(self.axes[0, 0], entry)
        self._plot_magnitude(self.axes[0, 1], entry)
        self._plot_phase(self.axes[0, 2], entry)
        self._plot_real(self.axes[1, 0], entry)
        self._plot_imag(self.axes[1, 1], entry)
        self._plot_drt(self.axes[1, 2], entry)
        self._plot_residual(self.axes[2, 0], entry, component='real')
        self._plot_residual(self.axes[2, 1], entry, component='imag')
        self._plot_score(self.axes[2, 2], entry)
        self.draw()
    
    def _plot_eis(self, ax, entry):
        if entry.method == 'BHT':
            ax.plot(entry.mu_Z_re, -entry.mu_Z_im, 'k', linewidth=2, label='$Z_\\mu$')
            ax.plot(entry.mu_Z_H_re_agm, -entry.mu_Z_H_im_agm, 'b', linewidth=2, label='$Z_H$')
        if entry.method != 'none':
            ax.plot(entry.Z_prime, -entry.Z_double_prime, 'or', markersize=3, label='$Z_{exp}$')
        else:
            ax.plot(entry.Z_prime, -entry.Z_double_prime, 'or', markersize=3)
        if entry.method == 'BHT':
            ax.legend(frameon=False, fontsize=8)
        ax.set_xlabel('$Z^{\\prime}/\\Omega$', fontsize=9)
        ax.set_ylabel('-$Z^{\\prime\\prime}/\\Omega$', fontsize=9)
        ax.ticklabel_format(axis="both", style="sci", scilimits=(0,0))
        ax.axis('equal')
    
    def _plot_magnitude(self, ax, entry):
        ax.semilogx(entry.freq, absolute(entry.Z_exp), 'or', markersize=3, label='$Z_{exp}$')
        if entry.method == 'BHT':
            ax.semilogx(entry.freq, absolute(entry.mu_Z_re + 1j * entry.mu_Z_im), 'k', linewidth=2, label='$Z_\\mu$')
            ax.semilogx(entry.freq, absolute(entry.mu_Z_H_re_agm + 1j * entry.mu_Z_H_im_agm), 'b', linewidth=2, label='$Z_H$')
        elif entry.method != 'none':
            ax.semilogx(entry.freq, absolute(entry.mu_Z_re + 1j * entry.mu_Z_im), 'k', linewidth=2, label='$Z_\\mu$')
        ax.set_xlim([min(entry.freq), max(entry.freq)])
        ax.set_xlabel('$f/Hz$', fontsize=9)
        ax.set_ylabel('$|Z|/\\Omega$', fontsize=9)
        if entry.method != 'none':
            ax.legend(frameon=False, fontsize=8)
    
    def _plot_phase(self, ax, entry):
        ax.semilogx(entry.freq, angle(entry.Z_exp, deg=True), 'or', markersize=3, label='$Z_{exp}$')
        if entry.method == 'BHT':
            ax.semilogx(entry.freq, angle(entry.mu_Z_re + 1j * entry.mu_Z_im, deg=True), 'k', linewidth=2, label='$Z_\\mu$')
            ax.semilogx(entry.freq, angle(entry.mu_Z_H_re_agm + 1j * entry.mu_Z_H_im_agm, deg=True), 'b', linewidth=2, label='$Z_H$')
        elif entry.method != 'none':
            ax.semilogx(entry.freq, angle(entry.mu_Z_re + 1j * entry.mu_Z_im, deg=True), 'k', linewidth=2, label='$Z_\\mu$')
        ax.set_xlim([min(entry.freq), max(entry.freq)])
        ax.set_xlabel('$f/Hz$', fontsize=9)
        ax.set_ylabel('$\\angle Z/^{\\circ}$', fontsize=9)
        if entry.method != 'none':
            ax.legend(frameon=False, fontsize=8)
    
    def _plot_real(self, ax, entry):
        ax.semilogx(entry.freq, entry.Z_prime, 'or', markersize=3, label='$Z^{\\prime}_{exp}$')
        if entry.method == 'BHT':
            ax.semilogx(entry.freq, entry.mu_Z_re, 'k', linewidth=2, label='$Z^{\\prime}_\\mu$')
            ax.semilogx(entry.freq, entry.mu_Z_H_re_agm, 'b', linewidth=2, label='$Z^{\\prime}_H$')
        elif entry.method != 'none':
            ax.semilogx(entry.freq, entry.mu_Z_re, 'k', linewidth=2, label='$Z^{\\prime}_\\mu$')
        ax.set_xlim([min(entry.freq), max(entry.freq)])
        ax.set_xlabel('$f/Hz$', fontsize=9)
        ax.set_ylabel('$Z^{\\prime}/\\Omega$', fontsize=9)
        if entry.method != 'none':
            ax.legend(frameon=False, fontsize=8)
    
    def _plot_imag(self, ax, entry):
        ax.semilogx(entry.freq, -entry.Z_double_prime, 'or', markersize=3, label='-$Z^{\\prime\\prime}_{exp}$')
        if entry.method == 'BHT':
            ax.semilogx(entry.freq, -entry.mu_Z_im, 'k', linewidth=2, label='-$Z^{\\prime\\prime}_\\mu$')
            ax.semilogx(entry.freq, -entry.mu_Z_H_im_agm, 'b', linewidth=2, label='-$Z^{\\prime\\prime}_H$')
        elif entry.method != 'none':
            ax.semilogx(entry.freq, -entry.mu_Z_im, 'k', linewidth=2, label='-$Z^{\\prime\\prime}_\\mu$')
        ax.set_xlim([min(entry.freq), max(entry.freq)])
        ax.set_xlabel('$f/Hz$', fontsize=9)
        ax.set_ylabel('-$Z^{\\prime\\prime}/\\Omega$', fontsize=9)
        if entry.method != 'none':
            ax.legend(frameon=False, fontsize=8)
    
    def _plot_drt(self, ax, entry):
        if entry.method == 'none' or not hasattr(entry, 'out_tau_vec'):
            self._plot_placeholder(ax, 'Run a solver to view the DRT')
            return
        if entry.method == 'simple':
            ax.semilogx(entry.out_tau_vec, entry.gamma, 'k', linewidth=2)
            y_min, y_max = 0, max(entry.gamma)
        elif entry.method == 'credit':
            ax.fill_between(entry.out_tau_vec, entry.lower_bound, entry.upper_bound, facecolor='lightgrey')
            ax.semilogx(entry.out_tau_vec, entry.gamma, color='black', linewidth=2, label='MAP')
            ax.semilogx(entry.out_tau_vec, entry.mean, color='blue', linewidth=2, label='Mean')
            y_min, y_max = 0, max(entry.upper_bound)
            ax.legend(frameon=False, fontsize=8)
        elif entry.method == 'BHT':
            ax.semilogx(entry.out_tau_vec, entry.mu_gamma_fine_re, 'b', linewidth=2, label='Re')
            ax.semilogx(entry.out_tau_vec, entry.mu_gamma_fine_im, 'k', linewidth=2, label='Im')
            data = np.concatenate((entry.mu_gamma_fine_re, entry.mu_gamma_fine_im))
            y_min, y_max = min(data), max(data)
            ax.legend(frameon=False, fontsize=8)
        elif entry.method == 'peak':
            ax.semilogx(entry.out_tau_vec, entry.gamma, 'k', linewidth=2)
            y_min, y_max = 0, max(entry.gamma)
        else:
            ax.semilogx(entry.out_tau_vec, entry.gamma, 'k', linewidth=2)
            y_min, y_max = 0, max(entry.gamma)
        ax.set_xlabel('$\\tau/s$', fontsize=9)
        ax.set_ylabel('$\\gamma(\\tau)/\\Omega$', fontsize=9)
        ax.set_ylim([y_min, 1.1 * y_max])
        ax.set_xlim([min(entry.out_tau_vec), max(entry.out_tau_vec)])
    
    def _plot_residual(self, ax, entry, component='real'):
        if entry.method == 'none':
            self._plot_placeholder(ax, 'Residuals available after a run')
            return
        freq = entry.freq
        if entry.method == 'BHT':
            if component == 'real':
                ax.fill_between(freq, -3 * entry.band_re_agm, 3 * entry.band_re_agm, facecolor='lightgrey')
                data = entry.res_H_re
                label = '$R_{\\infty}+Z_{H}^{\\prime}-Z^{\\prime}_{exp}$'
            else:
                ax.fill_between(freq, -3 * entry.band_im_agm, 3 * entry.band_im_agm, facecolor='lightgrey')
                data = entry.res_H_im
                label = '$\\omega L_{0}+Z_{H}^{\\prime\\prime}-Z^{\\prime\\prime}_{exp}$'
        else:
            if component == 'real':
                data = entry.res_re
                label = '$Z_{DRT}^{\\prime}-Z^{\\prime}_{exp}$'
            else:
                data = entry.res_im
                label = '$Z_{DRT}^{\\prime\\prime}-Z^{\\prime\\prime}_{exp}$'
        ax.semilogx(freq, data, 'or', markersize=3)
        ax.set_xlim([min(freq), max(freq)])
        y_max = max(absolute(data))
        ax.set_ylim([-1.1 * y_max, 1.1 * y_max])
        ax.set_xlabel('$f/Hz$', fontsize=9)
        ax.set_ylabel(f'{label}/\\Omega', fontsize=8)
        ax.ticklabel_format(axis='y', style='sci', scilimits=(0, 0))
    
    def _plot_score(self, ax, entry):
        if entry.method != 'BHT':
            self._plot_placeholder(ax, 'Scores available for BHT run')
            return
        Re_part = np.array([
            entry.out_scores['s_res_re'][0], entry.out_scores['s_res_re'][1], entry.out_scores['s_res_re'][2],
            entry.out_scores['s_mu_re'], entry.out_scores['s_HD_re'], entry.out_scores['s_JSD_re']
        ])
        Im_part = np.array([
            entry.out_scores['s_res_im'][0], entry.out_scores['s_res_im'][1], entry.out_scores['s_res_im'][2],
            entry.out_scores['s_mu_im'], entry.out_scores['s_HD_im'], entry.out_scores['s_JSD_im']
        ])
        x = np.arange(6)
        width = 0.35
        ax.bar(x - width / 2, Re_part * 100, width, label='Re part', color='blue')
        ax.bar(x + width / 2, Im_part * 100, width, label='Im part', color='black')
        ax.plot([-0.5, 5.5], [100, 100], '--k')
        ax.set_ylim([0, 125])
        ax.set_xlim([-0.5, 5.5])
        ax.set_xticks(x)
        ax.set_xticklabels((r'$s_{1\sigma}$', r'$s_{2\sigma}$', r'$s_{3\sigma}$', r'$s_{\mu}$', r'$s_{\rm HD}$', r'$s_{\rm JSD}$'), rotation=45, ha='right', fontsize=8)
        ax.set_ylabel('Scores (%)', fontsize=9)
        ax.legend(frameon=False, fontsize=8)
    
    def _plot_placeholder(self, ax, message):
        ax.text(0.5, 0.5, message, ha='center', va='center', wrap=True, fontsize=9, transform=ax.transAxes)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.set_frame_on(False)
            
if __name__ == "__main__": # starting the GUI when users run this file 
    
    app = QtWidgets.QApplication(sys.argv)
    MainWindow = GUI()
    MainWindow.show()
    sys.exit(app.exec_())


def launch_gui():
    app = QtWidgets.QApplication([])
    MainWindow = GUI()
    MainWindow.show()
    app.exec_()    
    
