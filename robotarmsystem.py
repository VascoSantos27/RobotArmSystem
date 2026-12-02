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
import classes
import cv2
import mediapipe as mp
from time import *
from math import *
from picamera2 import Picamera2

#classe principal de funcionamento do braço robótico
class RobotArmSystem:
    #construtor da classe
    def __init__(self,rate):
        super().__init__()

        self.track_state=0                  #0 for stopped, 1 for tracking
        self.control_state=0                #0 for stopped, 1 for tracking
        self.rate=rate                      #taxa mínima de renovação da interface
        self.current_time=time()            #variável de tempo atual
        self.initial_time=time()            #variável de tempo de início da aquisição
        self.servo_index=0                  #índice da parte da mão selecionada
        self.joint_index=0                  #índice do motor selecionado

        #flags para identificação do gesto
        self.is_hand_on_image=False         
        self.is_hand_upside=False
        self.is_hand_upside_down=False
        self.is_hand_facing_left=False
        self.is_hand_facing_right=False
        self.is_thumb_up=False
        self.is_index_up=False
        self.is_middle_up=False
        self.is_ring_up=False
        self.is_pinky_up=False
        self.is_hand_open=False
        self.is_hand_closed=False

        #dados adquiridos referentes à mão
        self.points=[[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],
                     [[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]]]
        #nomes dos motores
        self.servos=["Spin Servo","Claw Servo","Shoulder Servo","Elbow Servo"]
        #dados adquiridos referentes aos servos
        self.servo_positions=[[],[],[],[]]
        #posições atuais dos servos
        self.servo_current_positions=[90,90,90,45]
        #dados temporais
        self.t=[]
        #nomes das partes da mão que são monitorizadas
        self.pointsnames=["Wrist","Thumb Bone Base","Thumb Base", "Thumb Articulation","Thumb Tip","Index Base","Index 1st Articulation","Index 2nd Articulation",
                          "Index Tip","Middle Base","Middle 1st Articulation","Middle 2nd Articulation",
                          "Middle Tip","Ring Base","Ring 1st Articulation","Ring 2nd Articulation",
                          "Ring Tip","Pinky Base","Pinky 1st Articulation","Pinky 2nd Articulation",
                          "Pinky Tip"]
        #nomes dos dedos
        self.fingers=["Thumb","Index","Middle","Ring","Pinky"]
        #últimas coordenadas dos pontos da mão
        self.coordinates=[[],[],[],[],[],[],[],[],[],[],[],[],[],[],[],[],[],[],[],[],[]]
        #imagem atualmente visível na interface
        self.current_frame=QPixmap("imgs/no-image-available.jpg")

        #instância de comunicação com o arduino
        self.arduino=serial.Serial(methods.port_check(), 9600, timeout=1)

        #criação das janelas
        self.graph_window=classes.GraphWindow(rate)
        self.video_window=classes.VideoWindow(rate)
        self.button_window=classes.ButtonWindow()

        #ligação dos botões às respetivas funções
        self.video_window.trackbutton.clicked.connect(self.tracking)
        self.graph_window.trackbutton.clicked.connect(self.tracking)
        self.video_window.controlbutton.clicked.connect(self.set_control)
        self.graph_window.controlbutton.clicked.connect(self.set_control)
        self.video_window.savebutton.clicked.connect(self.save_data)
        self.graph_window.savebutton.clicked.connect(self.save_data)
        self.video_window.clearbutton.clicked.connect(self.clear_data)
        self.graph_window.clearbutton.clicked.connect(self.clear_data)
        self.video_window.resetbutton.clicked.connect(self.reset_arm)
        self.video_window.buttonbutton.clicked.connect(self.show_panel)
        self.button_window.spinclock.clicked.connect(self.spinclock)
        self.button_window.spinaclock.clicked.connect(self.spinaclock)
        self.button_window.openclaw.clicked.connect(self.openclaw)
        self.button_window.closeclaw.clicked.connect(self.closeclaw)
        self.button_window.raises.clicked.connect(self.raises)
        self.button_window.lowers.clicked.connect(self.lowers)
        self.button_window.raisee.clicked.connect(self.raisee)
        self.button_window.lowere.clicked.connect(self.lowere)

        #configuração das combo boxes para seleção de joints e servos
        self.graph_window.joint_box.activated.connect(self.change_joint)
        self.graph_window.servo_box.activated.connect(self.change_servo)

        #criação dos gráficos
        self.vplot=self.graph_window.vgraph.plot(self.t,self.points[self.joint_index][1],pen=pg.mkPen(color=(255,0,0)))
        self.hplot=self.graph_window.hgraph.plot(self.t,self.points[self.joint_index][0],pen=pg.mkPen(color=(0,255,0)))
        self.splot=self.graph_window.sgraph.plot(self.t,self.servo_positions[self.servo_index],pen=pg.mkPen(color=(0,0,255)))

        #instâncias para análise e desenho da mão na imagem capturada
        self.drawingModule=mp.solutions.drawing_utils
        self.handsModule=mp.solutions.hands
        self.hands=self.handsModule.Hands(static_image_mode=False, min_detection_confidence=0.7,min_tracking_confidence=0.7,max_num_hands=1)

        ##############Para usar com webcam########################
        #self.capture=cv2.VideoCapture(0)
        #self.fourcc=cv2.VideoWriter_fourcc("m","p","4","v")
        ##############Para usar com camera RPI####################
        self.camera=Picamera2()
        self.camera.start()
        ##########################################################

        #configuração da renovação da interface
        self.timer = QtCore.QTimer()
        self.timer.setInterval(rate)
        self.timer.timeout.connect(self.update_system)
        self.timer.start()

    #aquisição do tempo atual
    def get_current_time(self):
        self.current_time=time()-self.initial_time
        return self.current_time

    #ativação ou paragem da monitorização da mão e dos motores
    def tracking(self):
        #print("Tracking button pressed")
        if self.track_state==0:
            self.track_state=1
            self.video_window.trackbutton.setStyleSheet("background-color: red")
            self.video_window.trackbutton.setText("Stop Tracking")
            self.graph_window.trackbutton.setStyleSheet("background-color: red")
            self.graph_window.trackbutton.setText("Stop Tracking")
            self.video_window.buttonbutton.setEnabled(False)
            self.print_report("The system is now tracking your hand")
        else:
            self.track_state=0
            self.video_window.trackbutton.setStyleSheet("background-color: green")
            self.video_window.trackbutton.setText("Start Tracking")
            self.graph_window.trackbutton.setStyleSheet("background-color: green")
            self.graph_window.trackbutton.setText("Start Tracking")
            self.video_window.buttonbutton.setEnabled(True)
            if self.control_state==1:
                self.set_control()
            else:
                print(".")
            self.print_report("The system has stopped tracking your hand")

    #report da ação do sistema
    def print_report(self,text):
        #print(text)
        self.video_window.report_bar.setText("System report: "+text)
        self.graph_window.report_bar.setText("System report: "+text)
    
    #report do estado do sistema
    def print_status(self,text):
        #print(text)
        self.video_window.status_bar.setText("Tracking report: "+text)

    #report do movimento dos motores
    def print_servo(self,text):
        self.video_window.servo_bar.setText("Servo operation: "+text)
        
    #ativação do painel de controlo por botões
    def show_panel(self):
        self.button_window.show()
        
    #rodar o braço no sentido direto
    def spinaclock(self):
        self.arduino.write(str("0\n").encode("utf-8"))
        self.arduino.write(str("0\n").encode("utf-8"))
        self.arduino.write(str("0\n").encode("utf-8"))
        self.print_servo("Arm spinning anti-clockwise")
        if self.servo_current_positions[0]<180:
            self.servo_current_positions[0]+=1
        else:
            self.servo_current_positions[0]=180
            
    #rodar o braço no sentido horário
    def spinclock(self):
        self.arduino.write(str("1\n").encode("utf-8"))
        self.arduino.write(str("1\n").encode("utf-8"))
        self.arduino.write(str("1\n").encode("utf-8"))
        self.print_servo("Arm spinning clockwise")
        if self.servo_current_positions[0]>0:
            self.servo_current_positions[0]-=1
        else:
            self.servo_current_positions[0]=0
            
    #abrir a garra
    def openclaw(self):
        self.arduino.write(str("3\n").encode("utf-8"))
        self.arduino.write(str("3\n").encode("utf-8"))
        self.arduino.write(str("3\n").encode("utf-8"))
        self.print_servo("Opening claw")
        if self.servo_current_positions[1]>0:
            self.servo_current_positions[1]-=1
        else:
            self.servo_current_positions[1]=0
            
    #fechar a garra
    def closeclaw(self):
        self.arduino.write(str("2\n").encode("utf-8"))
        self.arduino.write(str("2\n").encode("utf-8"))
        self.arduino.write(str("2\n").encode("utf-8"))
        self.print_servo("Closing claw")
        if self.servo_current_positions[1]<180:
            self.servo_current_positions[1]+=1
        else:
            self.servo_current_positions[1]=180
            
    #levantar o ombro
    def raises(self):
        self.arduino.write(str("4\n").encode("utf-8"))
        self.arduino.write(str("4\n").encode("utf-8"))
        self.arduino.write(str("4\n").encode("utf-8"))
        self.print_servo("Lifting shoulder")
        if self.servo_current_positions[2]<180:
            self.servo_current_positions[2]+=1
        else:
            self.servo_current_positions[2]=180
            
    #baixar o ombro
    def lowers(self):
        self.arduino.write(str("5\n").encode("utf-8"))
        self.arduino.write(str("5\n").encode("utf-8"))
        self.arduino.write(str("5\n").encode("utf-8"))
        self.print_servo("Lowering shoulder")
        if self.servo_current_positions[2]>0:
            self.servo_current_positions[2]-=1
        else:
            self.servo_current_positions[2]=0
            
    #levantar o cotovelo
    def raisee(self):
        self.arduino.write(str("6\n").encode("utf-8"))
        self.arduino.write(str("6\n").encode("utf-8"))
        self.arduino.write(str("6\n").encode("utf-8"))
        self.print_servo("Extending elbow")
        if self.servo_current_positions[3]<90:
            self.servo_current_positions[3]+=1
        else:
            self.servo_current_positions[3]=90
            
    #baixar o cotovelo
    def lowere(self):
        self.arduino.write(str("7\n").encode("utf-8"))
        self.arduino.write(str("7\n").encode("utf-8"))
        self.arduino.write(str("7\n").encode("utf-8"))
        self.print_servo("Contracting elbow")
        if self.servo_current_positions[3]>0:
            self.servo_current_positions[3]-=1
        else:
            self.servo_current_positions[3]=0

    #guardar os dados
    def save_data(self):
        if self.track_state==0:
            self.print_report("Saving data...")
            self.video_window.trackbutton.setEnabled(False)
            self.graph_window.trackbutton.setEnabled(False)
            self.video_window.controlbutton.setEnabled(False)
            self.graph_window.controlbutton.setEnabled(False)
            self.video_window.clearbutton.setEnabled(False)
            self.graph_window.clearbutton.setEnabled(False)
            methods.data_write(self.t,self.v,"Time [s]\tVertical Position [px]","data/Vertical Position.txt")
            methods.data_write(self.t,self.h,"Time [s]\tHorizontal Position [px]","data/Horizontal Position.txt")
            methods.data_write(self.t,self.g,"Time [s]\tDistance between marks [px]","data/Distance between marks.txt")
            for i in range(0,20):
                methods.data_write(self.t,self.points[i][0],"Time [s]\t"+self.pointsnames[i]+" Vertical Position [px]","data/"+self.pointsnames[i]+" Vertical Data.txt")
                methods.data_write(self.t,self.points[i][1],"Time [s]\t"+self.pointsnames[i]+" Horizontal Position [px]","data/"+self.pointsnames[i]+" Horizontal Data.txt")
            for j in range(0,3):
                methods.data_write(self.t,self.servo_positions[i],"Time [s]\t"+self.servos[i]+" Angular Position [deg]","data/"+self.servos[i]+" Position Data.txt")
            self.print_report("Data saved")
            exporter=pg.exporters.ImageExporter(self.graph_window.vgraph.getPlotItem())
            exporter.export("plots/"+self.pointsnames[self.joint_index]+" Vertical Position.png")
            exporter=pg.exporters.ImageExporter(self.graph_window.hgraph.getPlotItem())
            exporter.export("plots/"+self.pointsnames[self.joint_index]+" Horizontal Position.png")
            exporter=pg.exporters.ImageExporter(self.graph_window.sgraph.getPlotItem())
            exporter.export("plots/"+self.servos[self.servo_index]+" Position.png")
            self.video_window.trackbutton.setEnabled(True)
            self.video_window.controlbutton.setEnabled(True)
            self.graph_window.trackbutton.setEnabled(True)
            self.graph_window.controlbutton.setEnabled(True)
            self.video_window.clearbutton.setEnabled(True)
            self.graph_window.clearbutton.setEnabled(True)
        else:
            self.print_report("Data can't be saved while acquiring")

    #limpar os dados
    def clear_data(self):
        if self.track_state==0:
            self.points=[[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],
                     [[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]],[[],[]]]
            self.coordinates=[[],[],[],[],[],[],[],[],[],[],[],[],[],[],[],[],[],[],[],[],[]]
            self.servo_positions=[[],[],[],[]]
            self.print_report("Data cleared")
            self.video_window.vert_label.setText(self.pointsnames[self.joint_index]+" Vertical Position: NA")
            self.video_window.horiz_label.setText(self.pointsnames[self.joint_index]+" Horizontal Position: NA")
            self.video_window.grab_label.setText(self.servos[self.servo_index]+" Current Position: NA")
            self.video_window.time_label.setText("Acquisition Time: 0 s")
            self.graph_window.vgraph.setXRange(0,self.t[-1]+self.rate*0.001*0.5)
            self.graph_window.vgraph.setYRange(0,490)
            self.vplot.setData(self.t,self.points[self.joint_index][1])
            self.graph_window.hgraph.setXRange(0,self.t[-1]+self.rate*0.001*0.5)
            self.graph_window.hgraph.setYRange(0,650)
            self.hplot.setData(self.t,self.points[self.joint_index][0])
            self.graph_window.sgraph.setXRange(0,self.t[-1]+self.rate*0.001*0.5)
            self.graph_window.sgraph.setYRange(0,490)
            self.splot.setData(self.t,self.servo_positions[self.servo_index])
        else:
            self.print_report("Data can't be cleared while tracking")

    #mostar a interface
    def show(self):
        self.graph_window.show()
        self.video_window.show()

    #mudar o joint selecionado
    def change_joint(self):
        self.joint_index=self.graph_window.joint_box.currentIndex()

    #mudar o motor selecionado
    def change_servo(self):
        self.servo_index=self.graph_window.servo_box.currentIndex()

    #ativar ou desativar o controlo do braço
    def set_control(self):
        if self.control_state==0:
            self.control_state=1
            self.print_report("Arm Remote Control enabled")
            self.graph_window.controlbutton.setText("Disable Arm Control")
            self.video_window.controlbutton.setText("Disable Arm Control")
        else:
            self.control_state=0
            self.print_report("Arm Remote Control disabled")
            self.graph_window.controlbutton.setText("Enable Arm Control")
            self.video_window.controlbutton.setText("Enable Arm Control")

    #aqusição da imagem e análise da mesma
    def image_analysis(self):
        self.is_hand_on_image=True
        ######Para usar com webcam########################
        #ret,frame=self.capture.read()
        #frame1=cv2.resize(frame,(640,480))
        ######Para usar com camara RPI#####################
        #os.system("libcamera-jpeg -t 1 -o imgs/frame.jpg -n --immediate -v 0")
        self.camera.capture_file("imgs/frame.jpg")
        frame1=cv2.imread("imgs/frame.jpg")
        ###################################################
        results=self.hands.process(cv2.cvtColor(frame1,cv2.COLOR_BGR2RGB))
        if results.multi_hand_landmarks != None:
            for handLandmarks in results.multi_hand_landmarks:
                self.drawingModule.draw_landmarks(frame1, handLandmarks, self.handsModule.HAND_CONNECTIONS)
                for point in self.handsModule.HandLandmark:  
                    normalizedLandmark = handLandmarks.landmark[point]
                    pixelCoordinatesLandmark= self.drawingModule._normalized_to_pixel_coordinates(normalizedLandmark.x, normalizedLandmark.y, 640, 480) 
                    if pixelCoordinatesLandmark:
                        x=640-float(pixelCoordinatesLandmark[0])
                        y=480-float(pixelCoordinatesLandmark[1])
                        self.points[point][0].append(float(x))
                        self.points[point][1].append(float(y))
                        self.coordinates[point]=[x,y]
                    else:
                        self.points[point][0].append(-1)
                        self.points[point][1].append(-1)
                        self.coordinates[point]=[-1,-1]
                        self.is_hand_on_image=False    
        else:
            point=0
            self.is_hand_on_image=False
            while point<21:
                self.points[point][0].append(-1)
                self.points[point][1].append(-1)
                self.coordinates[point]=[-1,-1]
                point+=1
        cv2.imwrite("imgs/current_frame.jpg",frame1)

    #análise do posicionamento/gesto feito pela mão
    def hand_analysis(self):
        status=""
        #checkar se a mão está toda na imagem
        if self.is_hand_on_image==False:
            self.print_status("The hand is not completely visible, gesture can't be verified")

        else:
            self.print_status("Hand fully trackable")
            #início da verificação do gesto da mão
            #verificar se a mão está virada para cima
            if (self.coordinates[0][1]<self.coordinates[2][1]) and (self.coordinates[0][1]<self.coordinates[5][1]) and (self.coordinates[0][1]<self.coordinates[9][1]) and (self.coordinates[0][1]<self.coordinates[13][1]) and (self.coordinates[0][1]<self.coordinates[17][1]):
                self.is_hand_upside=True
                self.is_hand_upside_down=False
                status=status+"Hand facing up; "
            #verificar se a mão está virada para baixo
            if (self.coordinates[0][1]>self.coordinates[2][1]) and (self.coordinates[0][1]>self.coordinates[5][1]) and (self.coordinates[0][1]>self.coordinates[9][1]) and (self.coordinates[0][1]>self.coordinates[13][1]) and (self.coordinates[0][1]>self.coordinates[17][1]):
                self.is_hand_upside=False
                self.is_hand_upside_down=True
                status=status+"Hand facing down; "
            #verificar se a mão está virada para a esquerda
            if (self.coordinates[0][0]>self.coordinates[1][0]) and (self.coordinates[0][0]>self.coordinates[5][0]) and (self.coordinates[0][0]>self.coordinates[9][0]) and (self.coordinates[0][0]>self.coordinates[13][0]) and (self.coordinates[0][0]>self.coordinates[17][0]):
                self.is_hand_facing_right=False
                self.is_hand_facing_left=True
                status=status+"Hand facing left; "
            #verificar se a mão está virada para a direita
            if (self.coordinates[0][0]<self.coordinates[1][0]) and (self.coordinates[0][0]<self.coordinates[5][0]) and (self.coordinates[0][0]<self.coordinates[9][0]) and (self.coordinates[0][0]<self.coordinates[13][0]) and (self.coordinates[0][0]<self.coordinates[17][0]):
                self.is_hand_facing_right=True
                self.is_hand_facing_left=False
                status=status+"Hand facing right; "
            #verificar se o polegar está levantado
            if not(((self.is_hand_upside==True) and (((self.coordinates[4][0]>self.coordinates[5][0]) and (self.coordinates[4][0]<self.coordinates[17][0])) or ((self.coordinates[4][0]<self.coordinates[5][0]) and (self.coordinates[4][0]>self.coordinates[17][0])))) or
                   ((self.is_hand_upside_down==True) and (((self.coordinates[4][0]>self.coordinates[5][0]) and (self.coordinates[4][0]<self.coordinates[17][0])) or ((self.coordinates[4][0]<self.coordinates[5][0]) and (self.coordinates[4][0]>self.coordinates[17][0]))))):
                self.is_thumb_up=True
                status=status+"Thumb up; "
            #verificar se o indicador está levantado
            if not(((self.coordinates[8][1]<self.coordinates[5][1]) and (self.coordinates[8][1]>self.coordinates[0][1])) or ((self.coordinates[8][1]>self.coordinates[5][1]) and (self.coordinates[8][1]<self.coordinates[0][1])) or
                   ((self.coordinates[8][0]<self.coordinates[5][0]) and (self.coordinates[8][0]>self.coordinates[0][0])) or ((self.coordinates[8][0]>self.coordinates[5][0]) and (self.coordinates[8][0]<self.coordinates[0][0]))):
                self.is_index_up=True
                status=status+"Index finger up; "
            #verificar se o dedo médio está levantado
            if not(((self.coordinates[12][1]<self.coordinates[9][1]) and (self.coordinates[12][1]>self.coordinates[0][1])) or ((self.coordinates[12][1]>self.coordinates[9][1]) and (self.coordinates[12][1]<self.coordinates[0][1])) or
                   ((self.coordinates[12][0]<self.coordinates[9][0]) and (self.coordinates[12][0]>self.coordinates[0][0])) or ((self.coordinates[12][0]>self.coordinates[9][0]) and (self.coordinates[12][0]<self.coordinates[0][0]))):
                self.is_middle_up=True
                status=status+"Middle finger up; "
            #verificar se o dedo anelar está levantado
            if not(((self.coordinates[16][1]<self.coordinates[13][1]) and (self.coordinates[16][1]>self.coordinates[0][1])) or ((self.coordinates[16][1]>self.coordinates[13][1]) and (self.coordinates[16][1]<self.coordinates[0][1])) or
                   ((self.coordinates[16][0]<self.coordinates[13][0]) and (self.coordinates[16][0]>self.coordinates[0][0])) or ((self.coordinates[16][0]>self.coordinates[13][0]) and (self.coordinates[16][0]<self.coordinates[0][0]))):
                self.is_ring_up=True
                status=status+"Ring finger up; "
            #verificar se o dado mindinho está levantado
            if not(((self.coordinates[20][1]<self.coordinates[17][1]) and (self.coordinates[20][1]>self.coordinates[0][1])) or ((self.coordinates[20][1]>self.coordinates[17][1]) and (self.coordinates[20][1]<self.coordinates[0][1])) or
                   ((self.coordinates[20][0]<self.coordinates[17][0]) and (self.coordinates[20][0]>self.coordinates[0][0])) or ((self.coordinates[20][0]>self.coordinates[17][0]) and (self.coordinates[20][0]<self.coordinates[0][0]))):
                self.is_pinky_up=True
                status=status+"Pinky up; "
            #se nenhum dos dedos estiver levantado, verificar que a mão está fechada
            if (self.is_thumb_up==False) and (self.is_index_up==False) and (self.is_middle_up==False) and (self.is_ring_up==False) and (self.is_pinky_up==False):
                self.is_hand_closed=True
                self.is_hand_open=False
                status=status+"Hand closed; "
            #se todos os dedos estiverem levantados, verificar que a mão está aberta
            if (self.is_thumb_up==True) and (self.is_index_up==True) and (self.is_middle_up==True) and (self.is_ring_up==True) and (self.is_pinky_up==True):
                self.is_hand_open=True
                self.is_hand_closed=False
            self.print_status(status)

    #comunicação com o arduino depois da identificação do gesto
    def arduino_com(self):
        if self.control_state==1:
            #polegar para a esquerda e indicador para cima para rodar o braço no sentido direto
            if (self.is_hand_upside==True) and (self.is_thumb_up==True) and (self.is_index_up==True) and (self.is_middle_up==False) and (self.is_ring_up==False) and (self.is_pinky_up==False) and (self.coordinates[4][0]<self.coordinates[1][0]):
                self.arduino.write(str("0\n").encode("utf-8"))
                self.print_servo("Arm spinning anti-clockwise")
                if self.servo_current_positions[0]<180:
                    self.servo_current_positions[0]+=1
                else:
                    self.servo_current_positions[0]=180
            #polegar para a direita e indicador para cima para rodar o braço no sentido horário
            if (self.is_hand_upside==True) and (self.is_thumb_up==True) and (self.is_index_up==True) and (self.is_middle_up==False) and (self.is_ring_up==False) and (self.is_pinky_up==False) and (self.coordinates[4][0]>self.coordinates[1][0]):
                self.arduino.write(str("1\n").encode("utf-8"))
                self.print_servo("Arm spinning clockwise")
                if self.servo_current_positions[0]>0:
                    self.servo_current_positions[0]-=1
                else:
                    self.servo_current_positions[0]=0
            #mão fechada para fechar a garra
            if (self.is_hand_closed==True):
                self.arduino.write(str("2\n").encode("utf-8"))
                self.print_servo("Closing claw")
                if self.servo_current_positions[1]<180:
                    self.servo_current_positions[1]+=1
                else:
                    self.servo_current_positions[1]=180
            #mindinho para cima para abrir a garra
            if (self.is_thumb_up==False) and (self.is_index_up==False) and (self.is_middle_up==False) and (self.is_ring_up==False) and (self.is_pinky_up==True):
                self.arduino.write(str("3\n").encode("utf-8"))
                self.print_servo("Opening claw")
                if self.servo_current_positions[1]>0:
                    self.servo_current_positions[1]-=1
                else:
                    self.servo_current_positions[1]=0
            #polegar para cima para levantar o ombro
            if ((self.is_hand_facing_left==True) or (self.is_hand_facing_right==True)) and (self.is_thumb_up==True) and (self.is_index_up==False) and (self.is_middle_up==False) and (self.is_ring_up==False) and (self.is_pinky_up==False) and (self.coordinates[4][1]>self.coordinates[1][1]):
                self.arduino.write(str("4\n").encode("utf-8"))
                self.print_servo("Lifting shoulder")
                if self.servo_current_positions[2]<180:
                    self.servo_current_positions[2]+=1
                else:
                    self.servo_current_positions[2]=180
            #polegar para baixo para baixar o ombro
            if ((self.is_hand_facing_left==True) or (self.is_hand_facing_right==True)) and (self.is_thumb_up==True) and (self.is_index_up==False) and (self.is_middle_up==False) and (self.is_ring_up==False) and (self.is_pinky_up==False) and (self.coordinates[4][1]<self.coordinates[1][1]):
                self.arduino.write(str("5\n").encode("utf-8"))
                self.print_servo("Lowering shoulder")
                if self.servo_current_positions[2]>0:
                    self.servo_current_positions[2]-=1
                else:
                    self.servo_current_positions[2]=0
            #indicador para cima para levantar o cotovelo
            if (self.is_hand_upside==True) and (self.is_thumb_up==False) and (self.is_index_up==True) and (self.is_middle_up==False) and (self.is_ring_up==False) and (self.is_pinky_up==False):
                self.arduino.write(str("6\n").encode("utf-8"))
                self.print_servo("Extending elbow")
                if self.servo_current_positions[3]<90:
                    self.servo_current_positions[3]+=1
                else:
                    self.servo_current_positions[3]=90
            #indicador para baixo para baixar o cotovelo
            if (self.is_hand_upside_down==True) and (self.is_thumb_up==False) and (self.is_index_up==True) and (self.is_middle_up==False) and (self.is_ring_up==False) and (self.is_pinky_up==False):
                self.arduino.write(str("7\n").encode("utf-8"))
                self.print_servo("Contracting elbow")
                if self.servo_current_positions[3]>0:
                    self.servo_current_positions[3]-=1
                else:
                    self.servo_current_positions[3]=0
            #indicador e dedo médio para fazer reset ao braço
            #if (self.is_hand_upside==True) and (self.is_thumb_up==False) and (self.is_index_up==True) and (self.is_middle_up==True) and (self.is_ring_up==False) and (self.is_pinky_up==False):
            #    self.arduino.write(str("8\n").encode("utf-8"))
            else:
                #print(".")
                self.print_servo("None")
                
        else:
            #print(".")
             self.print_servo("None")
        i=0
        while i<4:
            self.servo_positions[i].append(self.servo_current_positions[i])
            i+=1

    #fazer o reset das flags referentes ao gesto da mão
    def reset_hand_state(self):
        self.is_hand_on_image=False
        self.is_hand_upside=False
        self.is_hand_upside_down=False
        self.is_thumb_up=False
        self.is_index_up=False
        self.is_middle_up=False
        self.is_ring_up=False
        self.is_pinky_up=False
        self.is_hand_closed=False
    
    #fazer o reset da disposição do braço
    def reset_arm(self):
        if self.control_state==0:
            self.print_report("Resetting the positioning of the arm")
            self.graph_window.trackbutton.setEnabled(False)
            self.video_window.trackbutton.setEnabled(False)
            self.graph_window.controlbutton.setEnabled(False)
            self.video_window.controlbutton.setEnabled(False)
            self.arduino.write(str("8\n").encode("utf-8"))
            self.arduino.write(str("8\n").encode("utf-8"))
            self.arduino.write(str("8\n").encode("utf-8"))
            sleep(5)
            self.graph_window.trackbutton.setEnabled(True)
            self.video_window.trackbutton.setEnabled(True)
            self.graph_window.controlbutton.setEnabled(True)
            self.video_window.controlbutton.setEnabled(True)
            self.print_report("Arm position reset")
            self.servo_current_positions=[90,90,90,45]
        else:
            self.print_report("The arm can't be reset while stil being controlled")

    #atualização de todo o sistema (dados+interface)
    def update_system(self):
        if self.track_state==1:
            if len(self.t)<1:
                self.initial_time=time()
            self.get_current_time()
            self.t.append(self.current_time)
            self.image_analysis()
            self.hand_analysis()
            self.arduino_com()
            self.reset_hand_state()
            self.current_frame=QPixmap("imgs/current_frame.jpg")
            self.video_window.image.setPixmap(self.current_frame.transformed(QTransform().scale(-1.7,1.7),Qt.SmoothTransformation))
            self.video_window.vert_label.setText(self.pointsnames[self.joint_index]+" Vertical Position: "+str(self.points[self.joint_index][1][-1])+" px")
            self.video_window.horiz_label.setText(self.pointsnames[self.joint_index]+" Horizontal Position: "+str(self.points[self.joint_index][0][-1])+" px")
            self.video_window.grab_label.setText(self.servos[self.servo_index]+" Current position: "+str(float(round(self.servo_positions[self.servo_index][-1],2)))+" deg")
            self.video_window.time_label.setText("Acquisition Time: "+str(round(float(self.t[-1]),2))+" s")
            if len(self.points[self.joint_index][1])>0:
                self.graph_window.vgraph.setXRange(0,self.t[-1]+self.rate*0.001*0.5)
                self.graph_window.vgraph.setYRange(0,490)
                self.graph_window.vgraph.setTitle(self.pointsnames[self.joint_index]+" Vertical Position")
                self.vplot.setData(self.t,self.points[self.joint_index][1])
                self.graph_window.hgraph.setXRange(0,self.t[-1]+self.rate*0.001*0.5)
                self.graph_window.hgraph.setYRange(0,650)
                self.graph_window.hgraph.setTitle(self.pointsnames[self.joint_index]+" Horizontal Position")
                self.hplot.setData(self.t,self.points[self.joint_index][0])
                self.graph_window.sgraph.setXRange(0,self.t[-1]+self.rate*0.001*0.5)
                self.graph_window.sgraph.setYRange(0,180)
                self.graph_window.sgraph.setTitle(self.servos[self.servo_index]+" Current position")
                self.splot.setData(self.t,self.servo_positions[self.servo_index])
            
