#módulos a importar
import pyqtgraph as pg
import pyqtgraph.exporters
from PyQt5 import QtWidgets, QtCore, QtGui
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
from PyQt5.QtCore import *
import os
import serial
import cv2
import mediapipe as mp
from time import sleep

#criador de botões
def button_creator(name,widget,customization):
    button=QPushButton(name,widget)
    button.setStyleSheet(customization)
    return button

#criador de gráficos
def graph_creator(title=" ",xtitle=" ",ytitle=" ",xmin=0,xmax=1000,ymin=0,ymax=1000,background_color="black"):
    graphwidget=pg.PlotWidget(title=title)
    graphwidget.setLabel("bottom",text=xtitle)
    graphwidget.setLabel("left",text=ytitle)
    graphwidget.setBackground(background_color)
    graphwidget.setYRange(xmin,xmax)
    graphwidget.setXRange(ymin,ymax)
    return graphwidget

#deteção da porta onde o arduino está ligado
def port_check():
    path=" "
    if (os.path.exists("/dev/ttyACM0")):
        path="/dev/ttyACM0"
    if (os.path.exists("/dev/ttyACM1")):
        path="/dev/ttyACM1"
    if (os.path.exists("/dev/ttyACM2")):
        path="/dev/ttyACM2"
    if (path==" "):
        print("Arduino not detected...")
    return path

#escrita dos dados posicionais em ficheiros de texto
def data_write(xdata,ydata,header=" ",filename=" "):
    with open(filename,"w") as file:
        file.write(header+"\n")
        size=0
        if len(xdata)>=len(ydata):
            size=len(ydata)
        else:
            size=len(xdata)
        i=0
        while i<size:
            file.write(str(xdata[i])+"\t"+str(ydata[i])+"\n")
            i+=1

    
