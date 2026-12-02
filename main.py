import pyqtgraph as pg
import pyqtgraph.exporters
from PyQt5 import QtWidgets, QtCore, QtGui
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
import os
import serial
import classes
import methods
import robotarmsystem
import cv2
import mediapipe as mp
from time import sleep

if __name__=="__main__":

    #taxa de renovação mínima da interface
    update_rate = 100

    #verificação opcional de ligação do arduino
    check_path = 0

    #inicialização do sistema com verificação da porta do arduino
    if check_path == 1:
        path=methods.port_check()

        if path==" ":
            print("The system will not be executed...")

        else:
            app=QApplication(["Robot Arm - Control Interface"])
            system_prog=robotarmsystem.RobotArmSystem(update_rate)
            system_prog.show()
            app.exec()
    #inicialização do sistema sem verificação da porta do arduino
    else:
        app=QApplication(["Robot Arm - Control Interface"])
        system_prog=robotarmsystem.RobotArmSystem(update_rate)
        system_prog.show()
        app.exec()
