import pyqtgraph as pg
import pyqtgraph.exporters
from PyQt5 import QtWidgets, QtCore, QtGui
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *
import os
import serial
import methods
import cv2
import mediapipe as mp
from time import sleep

#abaixo estão definidas as classes que constituem as janelas
#aqui são inicializados todos os seus objetos, mas não lhes é atribuído nenhuma função ou modo de funcionamento

#janela de visualização
class VideoWindow(QMainWindow):
    def __init__(self,rate):
        super().__init__()
        self.window_wid=950
        self.window_hei=1000
        self.window_xpos=0
        self.window_ypos=100
        self.setGeometry(self.window_xpos,self.window_ypos,self.window_wid,self.window_hei)
        self.setWindowTitle("Robot Arm - Video Interface")
        self.setStyleSheet("background-color: rgb(50,50,50); color: white")
        self.setWindowIcon(QtGui.QIcon("imgs/icon.jpeg"))

        main_layout=QVBoxLayout()
        main_box=QWidget()

        button_layout=QHBoxLayout()
        button_box=QWidget()

        label_layout=QHBoxLayout()
        label_box=QWidget()

        video_layout=QVBoxLayout()
        video_box=QWidget()

        self.trackbutton=methods.button_creator("Start Tracking",self,"background-color: green")
        button_layout.addWidget(self.trackbutton)
        self.controlbutton=methods.button_creator("Enable Arm Control",self,"background-color: rgb(0,0,250)")
        button_layout.addWidget(self.controlbutton)
        self.buttonbutton=methods.button_creator("Control Panel",self,"background-color: purple")
        button_layout.addWidget(self.buttonbutton)
        self.resetbutton=methods.button_creator("Reset Arm Position",self,"background-color: orange")
        button_layout.addWidget(self.resetbutton)
        self.savebutton=methods.button_creator("Save Data",self,"background-color: yellow; color: black")
        button_layout.addWidget(self.savebutton)
        self.clearbutton=methods.button_creator("Clear Data",self,"background-color: black")
        button_layout.addWidget(self.clearbutton)

        self.vert_label=QLabel("Wrist Vertical Position: N/A")
        self.vert_label.adjustSize()
        label_layout.addWidget(self.vert_label)
        self.horiz_label=QLabel("Wrist Horizontal Position: N/A")
        self.horiz_label.adjustSize()
        label_layout.addWidget(self.horiz_label)
        self.grab_label=QLabel("Spin Servo Current Position: N/A")
        self.grab_label.adjustSize()
        label_layout.addWidget(self.grab_label)
        self.time_label=QLabel("Acquisition Time: N/A")
        self.time_label.adjustSize()
        label_layout.addWidget(self.time_label)

        self.image=QLabel(" ")
        self.image.setPixmap(QPixmap("imgs/no-image-found.png").transformed(QTransform().scale(3,3),Qt.SmoothTransformation))
        video_layout.addWidget(self.image)

        self.status_bar=QLabel("Current operation being executed: No operation")
        self.status_bar.adjustSize()
        self.status_bar.setStyleSheet("background-color: gray")
        video_layout.addWidget(self.status_bar)

        self.servo_bar=QLabel("Servo operation: None")
        self.servo_bar.adjustSize()
        self.servo_bar.setStyleSheet("background-color: white; color: black")
        video_layout.addWidget(self.servo_bar)

        self.report_bar=QLabel("This is a report bar")
        self.report_bar.adjustSize()
        self.report_bar.setStyleSheet("background-color: black")
        video_layout.addWidget(self.report_bar)

        button_box.setLayout(button_layout)
        main_layout.addWidget(button_box)
        label_box.setLayout(label_layout)
        main_layout.addWidget(label_box)
        video_box.setLayout(video_layout)
        main_layout.addWidget(video_box)
        main_box.setLayout(main_layout)
        self.setCentralWidget(main_box)

#janela com gráficos
class GraphWindow(QMainWindow):
    def __init__(self,rate):
        super().__init__()
        self.window_wid=950
        self.window_hei=1000
        self.window_xpos=1000
        self.window_ypos=100
        self.setGeometry(self.window_xpos,self.window_ypos,self.window_wid,self.window_hei)
        self.setWindowTitle("Robot Arm - Statistics Interface")
        self.setStyleSheet("background-color: rgb(50,50,50); color: white")
        self.setWindowIcon(QtGui.QIcon("imgs/icon.jpeg"))

        main_layout=QVBoxLayout()
        main_box=QWidget()

        button_layout=QHBoxLayout()
        button_box=QWidget()

        graph_layout=QVBoxLayout()
        graph_box=QWidget()

        self.trackbutton=methods.button_creator("Start Tracking",self,"background-color: green")
        button_layout.addWidget(self.trackbutton)
        self.controlbutton=methods.button_creator("Enable Arm Control",self,"background-color: rgb(0,0,250)")
        button_layout.addWidget(self.controlbutton)
        self.savebutton=methods.button_creator("Save Data",self,"background-color: yellow; color: black")
        button_layout.addWidget(self.savebutton)
        self.clearbutton=methods.button_creator("Clear Data",self,"background-color: black")
        button_layout.addWidget(self.clearbutton)
        self.joint_box=QComboBox(self)
        pointsnames=["Wrist","Thumb Bone Base","Thumb Base", "Thumb Articulation","Thumb Tip","Index Base","Index 1st Articulation","Index 2nd Articulation",
                          "Index Tip","Middle Base","Middle 1st Articulation","Middle 2nd Articulation",
                          "Middle Tip","Ring Base","Ring 1st Articulation","Ring 2nd Articulation",
                          "Ring Tip","Pinky Base","Pinky 1st Articulation","Pinky 2nd Articulation",
                          "Pinky Tip"]
        for i in pointsnames:
            self.joint_box.addItem(i)
        button_layout.addWidget(self.joint_box)
        self.servo_box=QComboBox(self)
        servos=["Spin Servo","Claw Servo","Shoulder Servo","Elbow Servo"]
        for i in servos:
            self.servo_box.addItem(i)
        button_layout.addWidget(self.servo_box)

        self.vgraph=methods.graph_creator("Wrist Vertical positioning","Time [s]", "Position [px]",0,100,0,490,"black")
        graph_layout.addWidget(self.vgraph)
        self.hgraph=methods.graph_creator("Wrist Horizontal positioning","Time [s]", "Position [px]",0,100,0,650,"black")
        graph_layout.addWidget(self.hgraph)
        self.sgraph=methods.graph_creator("Spin Servo positioning","Time [s]", "Position [px]",0,100,0,180,"black")
        graph_layout.addWidget(self.sgraph)

        self.report_bar=QLabel("This is a report bar")
        self.report_bar.setStyleSheet("background-color: black")

        button_box.setLayout(button_layout)
        main_layout.addWidget(button_box)
        graph_box.setLayout(graph_layout)
        main_layout.addWidget(graph_box)
        main_layout.addWidget(self.report_bar)
        main_box.setLayout(main_layout)
        self.setCentralWidget(main_box)

#janela com botões para controlar o braço
class ButtonWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.window_wid=950
        self.window_hei=800
        self.window_xpos=500
        self.window_ypos=100
        self.setGeometry(self.window_xpos,self.window_ypos,self.window_wid,self.window_hei)
        self.setWindowTitle("Robot Arm - Control Interface")
        self.setStyleSheet("background-color: rgb(50,50,50); color: white")
        self.setWindowIcon(QtGui.QIcon("imgs/icon.jpeg"))
        
        main_layout=QVBoxLayout()
        main_box=QWidget()
        
        spin_layout=QHBoxLayout()
        spin_box=QWidget()
        self.spinclock=methods.button_creator("Spin Clockwise",self," ")
        self.spinaclock=methods.button_creator("Spin Anti-clockwise",self," ")
        spin_layout.addWidget(self.spinclock)
        spin_layout.addWidget(self.spinaclock)
        spin_box.setLayout(spin_layout)
        
        claw_layout=QHBoxLayout()
        claw_box=QWidget()
        self.openclaw=methods.button_creator("Open Claw",self," ")
        self.closeclaw=methods.button_creator("Close Claw",self," ")
        claw_layout.addWidget(self.openclaw)
        claw_layout.addWidget(self.closeclaw)
        claw_box.setLayout(claw_layout)
        
        shoulder_layout=QHBoxLayout()
        shoulder_box=QWidget()
        self.raises=methods.button_creator("Raise Shoulder",self," ")
        self.lowers=methods.button_creator("Lower Shoulder",self," ")
        shoulder_layout.addWidget(self.raises)
        shoulder_layout.addWidget(self.lowers)
        shoulder_box.setLayout(shoulder_layout)
        
        elbow_layout=QHBoxLayout()
        elbow_box=QWidget()
        self.raisee=methods.button_creator("Raise Elbow",self," ")
        self.lowere=methods.button_creator("Lower Elbow",self," ")
        elbow_layout.addWidget(self.raisee)
        elbow_layout.addWidget(self.lowere)
        elbow_box.setLayout(elbow_layout)
        
        spin_label=QLabel("Spin Servo")
        claw_label=QLabel("Claw Servo")
        shoulder_label=QLabel("Shoulder Servo")
        elbow_label=QLabel("Elbow Servo")
        
        main_layout.addWidget(spin_label)
        main_layout.addWidget(spin_box)
        main_layout.addWidget(claw_label)
        main_layout.addWidget(claw_box)
        main_layout.addWidget(shoulder_label)
        main_layout.addWidget(shoulder_box)
        main_layout.addWidget(elbow_label)
        main_layout.addWidget(elbow_box)
        main_box.setLayout(main_layout)
        self.setCentralWidget(main_box)
        
        
        
