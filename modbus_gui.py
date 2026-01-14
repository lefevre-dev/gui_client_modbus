# -*- coding: utf-8 -*-
import sys
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                              QHBoxLayout, QTableWidget, QTableWidgetItem, 
                              QPushButton, QLabel, QSpinBox, QLineEdit, QComboBox,
                              QMessageBox, QHeaderView, QGroupBox)
from PyQt5.QtCore import QTimer, Qt
from PyQt5.QtGui import QColor
from pymodbus.client import ModbusTcpClient


class ModbusGUI(QMainWindow):
    def __init__(self):
        super().__init__()
        self.client = None
        self.connected = False
        self.timer = QTimer()
        self.timer.timeout.connect(self.refresh_data)
        
        # Configuration des plages de registres à lire
        self.register_config = {
            'coils': {'start': 0, 'count': 20},
            'discrete_inputs': {'start': 0, 'count': 20},
            'holding_registers': {'start': 0, 'count': 50},
            'input_registers': {'start': 0, 'count': 50}
        }
        
        self.init_ui()
        
    def init_ui(self):
        """Initialise l'interface utilisateur"""
        self.setWindowTitle("Lecteur de Registres Modbus TCP (v1.1)")
        self.setGeometry(100, 100, 1000, 700)
        
        # Widget central
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QVBoxLayout(central_widget)
        
        # Section de connexion
        connection_group = QGroupBox("Connexion Modbus")
        connection_layout = QHBoxLayout()
        
        # IP Address
        connection_layout.addWidget(QLabel("Adresse IP:"))
        self.ip_input = QLineEdit("127.0.0.1")
        self.ip_input.setMaximumWidth(150)
        connection_layout.addWidget(self.ip_input)
        
        # Port
        connection_layout.addWidget(QLabel("Port:"))
        self.port_input = QSpinBox()
        self.port_input.setRange(1, 65535)
        self.port_input.setValue(502)
        self.port_input.setMaximumWidth(100)
        connection_layout.addWidget(self.port_input)

        connection_layout.addWidget(QLabel("Unit/Slave:"))
        self.unit_id_input = QSpinBox()
        self.unit_id_input.setRange(0, 255)
        self.unit_id_input.setValue(0)
        self.unit_id_input.setMaximumWidth(100)
        connection_layout.addWidget(self.unit_id_input)
        
        # Connect button
        self.connect_btn = QPushButton("Connecter")
        self.connect_btn.clicked.connect(self.toggle_connection)
        connection_layout.addWidget(self.connect_btn)
        
        # Status label
        self.status_label = QLabel("Déconnecté")
        self.status_label.setStyleSheet("color: red; font-weight: bold;")
        connection_layout.addWidget(self.status_label)
        
        connection_layout.addStretch()
        connection_group.setLayout(connection_layout)
        main_layout.addWidget(connection_group)
        
        # Section de configuration des registres
        config_group = QGroupBox("Configuration des registres")
        config_layout = QHBoxLayout()
        
        config_layout.addWidget(QLabel("Adresse de départ:"))
        self.start_addr_input = QSpinBox()
        self.start_addr_input.setRange(0, 65535)
        self.start_addr_input.setValue(0)
        self.start_addr_input.valueChanged.connect(self.update_table_size)  
        config_layout.addWidget(self.start_addr_input)
        
        config_layout.addWidget(QLabel("Nombre de registres:"))
        self.count_input = QSpinBox()
        self.count_input.setRange(1, 125)
        self.count_input.setValue(50)
        self.count_input.valueChanged.connect(self.update_table_size)  
        config_layout.addWidget(self.count_input)
        
        config_layout.addWidget(QLabel("Type:"))
        self.register_type_combo = QComboBox()
        self.register_type_combo.addItems([
            "Holding Registers (03)",
            "Input Registers (04)",
            "Coils (01)",
            "Discrete Inputs (02)"
        ])
        self.register_type_combo.currentIndexChanged.connect(self.update_table_size)
        config_layout.addWidget(self.register_type_combo)
        
        config_layout.addStretch()
        config_group.setLayout(config_layout)
        main_layout.addWidget(config_group)
        
        # Section de rafraîchissement
        refresh_group = QGroupBox("Rafraîchissement")
        refresh_layout = QHBoxLayout()
        
        refresh_layout.addWidget(QLabel("Intervalle (ms):"))
        self.refresh_spinbox = QSpinBox()
        self.refresh_spinbox.setRange(100, 10000)
        self.refresh_spinbox.setValue(1000)
        self.refresh_spinbox.setSingleStep(100)
        self.refresh_spinbox.valueChanged.connect(self.update_refresh_rate)
        refresh_layout.addWidget(self.refresh_spinbox)
        
        self.auto_refresh_btn = QPushButton("Démarrer le rafraîchissement")
        self.auto_refresh_btn.clicked.connect(self.toggle_auto_refresh)
        self.auto_refresh_btn.setEnabled(False)
        refresh_layout.addWidget(self.auto_refresh_btn)
        
        self.manual_refresh_btn = QPushButton("Rafraîchir maintenant")
        self.manual_refresh_btn.clicked.connect(self.refresh_data)
        self.manual_refresh_btn.setEnabled(False)
        refresh_layout.addWidget(self.manual_refresh_btn)
        
        refresh_layout.addStretch()
        refresh_group.setLayout(refresh_layout)
        main_layout.addWidget(refresh_group)

        self.write_group = QGroupBox("Écriture")
        write_layout = QHBoxLayout()

        write_layout.addWidget(QLabel("Type:"))
        self.write_reg_type_combo = QComboBox()
        self.write_reg_type_combo.addItems([
            "Coils (01)"
        ])
        self.write_reg_type_combo.setEnabled(False)
        write_layout.addWidget(self.write_reg_type_combo)

        write_layout.addWidget(QLabel("Adresse:"))
        self.write_addr_input = QSpinBox()
        self.write_addr_input.setRange(0, 65535)
        self.write_addr_input.setValue(0)
        self.write_addr_input.setMaximumWidth(120)
        write_layout.addWidget(self.write_addr_input)

        write_layout.addWidget(QLabel("Valeur brute:"))
        self.write_raw_value_input = QLineEdit("0")
        self.write_raw_value_input.setMaximumWidth(180)
        write_layout.addWidget(self.write_raw_value_input)

        write_layout.addWidget(QLabel("Type valeur:"))
        self.write_value_type_combo = QComboBox()
        self.write_value_type_combo.addItems([
            "Bool"
        ])
        self.write_value_type_combo.setEnabled(False)
        write_layout.addWidget(self.write_value_type_combo)

        self.write_btn = QPushButton("Écrire")
        self.write_btn.clicked.connect(self.write_coil)
        write_layout.addWidget(self.write_btn)

        write_layout.addStretch()
        self.write_group.setLayout(write_layout)
        self.write_group.setEnabled(False)
        main_layout.addWidget(self.write_group)
        
        # Tableau des registres
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels([
            "Type", "Adresse", "Valeur (Déc)", "Valeur (Hex)", "Valeur (Bin)"
        ])
        
        # Ajuster les colonnes
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        header.setSectionResizeMode(3, QHeaderView.Stretch)
        header.setSectionResizeMode(4, QHeaderView.Stretch)
        
        main_layout.addWidget(self.table)
        
    def toggle_connection(self):
        """Connecter ou déconnecter du serveur Modbus"""
        if not self.connected:
            try:
                ip = self.ip_input.text().strip()
                port = self.port_input.value()
                
                # Validation de l'adresse IP
                if not ip:
                    raise Exception("Veuillez entrer une adresse IP")
                
                # S'assurer que l'IP est en ASCII pur (pas d'accents ou caractères spéciaux)
                try:
                    ip.encode('ascii')
                except UnicodeEncodeError:
                    raise Exception("L'adresse IP contient des caractères invalides")
                
                # Créer le client Modbus TCP
                self.client = ModbusTcpClient(host=ip, port=port, timeout=10)
                
                if self.client.connect():
                    self.connected = True
                    self.status_label.setText("Connecté à {}:{}".format(ip, port))
                    self.status_label.setStyleSheet("color: green; font-weight: bold;")
                    self.connect_btn.setText("Déconnecter")
                    self.auto_refresh_btn.setEnabled(True)
                    self.manual_refresh_btn.setEnabled(True)
                    self.write_group.setEnabled(True)
                    self.ip_input.setEnabled(False)
                    self.port_input.setEnabled(False)
                    self.unit_id_input.setEnabled(False)
                    
                    # Initialiser le tableau et lire les données
                    self.init_table()
                    self.refresh_data()
                    
            except Exception as e:
                error_msg = str(e)
                if 'idna' in error_msg.lower():
                    error_msg = "Erreur d'encodage de l'adresse IP.\nAssurez-vous que l'adresse ne contient que des chiffres et des points."
                QMessageBox.critical(self, "Erreur de connexion", 
                                   "Impossible de se connecter au serveur Modbus:\n{}".format(error_msg))
        else:
            # Déconnexion
            if self.timer.isActive():
                self.timer.stop()
            
            if self.client:
                self.client.close()
                
            self.connected = False
            self.status_label.setText("Déconnecté")
            self.status_label.setStyleSheet("color: red; font-weight: bold;")
            self.connect_btn.setText("Connecter")
            self.auto_refresh_btn.setEnabled(False)
            self.auto_refresh_btn.setText("Démarrer le rafraîchissement")
            self.manual_refresh_btn.setEnabled(False)
            self.write_group.setEnabled(False)
            self.ip_input.setEnabled(True)
            self.port_input.setEnabled(True)
            self.unit_id_input.setEnabled(True)
            self.table.setRowCount(0)
            
    def init_table(self):
        """Initialise le tableau avec les adresses de registres"""
        if not self.client:
            return
            
        start_addr = self.start_addr_input.value()
        count = self.count_input.value()
        reg_type = self.register_type_combo.currentText()
        
        self.table.setRowCount(count)
        
        for i in range(count):
            addr = start_addr + i
            
            # Type de registre
            type_item = QTableWidgetItem(reg_type.split()[0])
            self.table.setItem(i, 0, type_item)
            
            # Adresse
            addr_item = QTableWidgetItem(str(addr))
            self.table.setItem(i, 1, addr_item)
            
            # Valeurs (seront remplies lors du refresh)
            self.table.setItem(i, 2, QTableWidgetItem(""))
            self.table.setItem(i, 3, QTableWidgetItem(""))
            self.table.setItem(i, 4, QTableWidgetItem(""))
            
            # Couleurs alternées pour meilleure lisibilité
            if i % 2 == 0:
                for col in range(5):
                    self.table.item(i, col).setBackground(QColor(240, 240, 240))
                    
    def update_table_size(self):
        """Met à jour le tableau lorsque le nombre de registres ou l'adresse de départ change"""
        if hasattr(self, 'table') and self.connected:
            self.init_table()
            self.refresh_data()
            
    def refresh_data(self):
        """Rafraîchit les valeurs des registres"""
        if not self.connected or not self.client:
            return
            
        try:
            start_addr = self.start_addr_input.value()
            count = self.count_input.value()
            reg_type_text = self.register_type_combo.currentText()
            unit_id = self.unit_id_input.value()
            
            # Vérifier si le client est toujours connecté
            if not self.client.is_socket_open():
                if not self.client.connect():
                    raise Exception("Connexion perdue avec le serveur Modbus")

            def read_with_unit(method, *args, **kwargs):
                try:
                    return method(*args, slave=unit_id, **kwargs)
                except TypeError:
                    return method(*args, unit=unit_id, **kwargs)
            
            # Lire les registres selon le type
            if "Holding" in reg_type_text:
                result = read_with_unit(self.client.read_holding_registers, start_addr, count=count)
                if result.isError():
                    raise Exception(f"Erreur de lecture Holding Registers: {result}")
                values = result.registers
                
            elif "Input Registers" in reg_type_text:
                result = read_with_unit(self.client.read_input_registers, start_addr, count=count)
                if result.isError():
                    raise Exception(f"Erreur de lecture Input Registers: {result}")
                values = result.registers
                
            elif "Coils" in reg_type_text:
                result = read_with_unit(self.client.read_coils, start_addr, count=count)
                if result.isError():
                    raise Exception(f"Erreur de lecture Coils: {result}")
                values = result.bits[:count]
                
            elif "Discrete" in reg_type_text:
                result = read_with_unit(self.client.read_discrete_inputs, start_addr, count=count)
                if result.isError():
                    raise Exception(f"Erreur de lecture Discrete Inputs: {result}")
                values = result.bits[:count]
            
            # Mettre à jour le tableau
            for i, value in enumerate(values):
                if i >= self.table.rowCount():
                    break
                    
                # Valeur décimale
                dec_item = self.table.item(i, 2)
                if "Coils" in reg_type_text or "Discrete" in reg_type_text:
                    dec_item.setText("1" if value else "0")
                    dec_item.setForeground(QColor(0, 150, 0) if value else QColor(150, 0, 0))
                else:
                    dec_item.setText(str(value))
                    dec_item.setForeground(QColor(0, 0, 0))
                
                # Valeur hexadécimale
                hex_item = self.table.item(i, 3)
                hex_item.setText(f"0x{value:04X}" if isinstance(value, int) else ("0x1" if value else "0x0"))
                
                # Valeur binaire
                bin_item = self.table.item(i, 4)
                if isinstance(value, int):
                    bin_item.setText(f"{value:016b}")
                else:
                    bin_item.setText("1" if value else "0")
                    
        except Exception as e:
            QMessageBox.warning(self, "Erreur de lecture", 
                              "Erreur lors de la lecture des registres:\n"
                              f"Type={self.register_type_combo.currentText()} Start={self.start_addr_input.value()} Count={self.count_input.value()} Unit={self.unit_id_input.value()}\n"
                              f"{type(e).__name__}: {str(e)}")
            
    def toggle_auto_refresh(self):
        """Active ou désactive le rafraîchissement automatique"""
        if self.timer.isActive():
            self.timer.stop()
            self.auto_refresh_btn.setText("Démarrer le rafraîchissement")
        else:
            interval = self.refresh_spinbox.value()
            self.timer.start(interval)
            self.auto_refresh_btn.setText("Arrêter le rafraîchissement")
            
    def update_refresh_rate(self):
        """Met à jour l'intervalle de rafraîchissement"""
        if self.timer.isActive():
            interval = self.refresh_spinbox.value()
            self.timer.setInterval(interval)

    def write_coil(self):
        if not self.connected or not self.client:
            return

        try:
            addr = self.write_addr_input.value()
            unit_id = self.unit_id_input.value()
            raw = self.write_raw_value_input.text().strip().lower()

            if raw in {"1", "true", "vrai", "on", "yes"}:
                value = True
            elif raw in {"0", "false", "faux", "off", "no"}:
                value = False
            else:
                raise Exception("Valeur booléenne invalide (ex: 0/1, true/false)")

            if not self.client.is_socket_open():
                if not self.client.connect():
                    raise Exception("Connexion perdue avec le serveur Modbus")

            try:
                result = self.client.write_coil(addr, value, slave=unit_id)
            except TypeError:
                result = self.client.write_coil(addr, value, unit=unit_id)

            if result.isError():
                raise Exception(str(result))
            self.refresh_data()
        except Exception as e:
            QMessageBox.warning(self, "Erreur d'écriture",
                                f"Erreur lors de l'écriture:\nAdresse={self.write_addr_input.value()} Unit={self.unit_id_input.value()}\n"
                                f"{type(e).__name__}: {str(e)}")


def main():
    app = QApplication(sys.argv)
    window = ModbusGUI()
    window.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
