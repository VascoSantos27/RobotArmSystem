#include <Servo.h>

Servo spin_servo;
Servo claw_servo;
Servo shoulder_servo;
Servo elbow_servo;

const int spin_pin=4;
const int claw_pin=5;
const int shoulder_pin=6;
const int elbow_pin=7;

int spin_pos=90;
int claw_pos=90;
int shoulder_pos=90;
int elbow_pos=90;

int flag=10;
int rate=100;
String cmd=" ";
int counter=0;
int input=10;
int prev_input=9;

void(* resetFunc) (void) = 0;

void increaseServoPosition(Servo servo,int pos){
  if (servo.read()!=180){servo.write(pos);}
}
void decreaseServoPosition(Servo servo,int pos){
  if (servo.read()!=0){servo.write(pos);}  
}
int checkIfFlag(){
  if(Serial.available()>0){
          cmd=Serial.readStringUntil('\n');
          input=cmd.toInt();
  }

  if (input==prev_input){counter+=1;}
  else{
    prev_input=input;
    counter=0;
  }

  if(counter>2){
    return input;
  }
  else{
    return 10;
  }
}

void setup() {
  // put your setup code here, to run once:
  Serial.begin(9600);
  spin_servo.attach(spin_pin);
  delay(1000);
  claw_servo.attach(claw_pin);
  delay(1000);
  shoulder_servo.attach(shoulder_pin);
  delay(1000);
  elbow_servo.attach(elbow_pin);
  delay(1000);
  spin_pos=spin_servo.read();
  claw_pos=claw_servo.read();
  shoulder_pos=shoulder_servo.read();
  elbow_pos=elbow_servo.read();  
}

void loop() {

  flag=checkIfFlag();

 if(flag!=10){
   Serial.println(flag);
   delay(100);
 }
 
    //quando o programa está em 0, o braço roda anti-clockwise
        if(flag==0){
            spin_pos+=1;
            increaseServoPosition(spin_servo,spin_pos);
            //Serial.println("0");
            //delay(100);
        }
    //quando o arduino recebe um 1
        if(flag==1){
            spin_pos-=1;
            decreaseServoPosition(spin_servo,spin_pos);
            //Serial.println("1");
            //delay(100);
        }
        if(flag==2){
            spin_pos+=1;
            increaseServoPosition(claw_servo,claw_pos);
            //Serial.println("2");
            //delay(100);
        }
        if(flag==3){
            spin_pos-=1;
            decreaseServoPosition(claw_servo,claw_pos);
            //Serial.println("3");
            //delay(100);
        }
        if(flag==4){
            shoulder_pos+=1;
            increaseServoPosition(shoulder_servo,shoulder_pos);
            //Serial.println("4");
            //delay(100);      
        }
        if(flag==5){
            shoulder_pos-=1;
            decreaseServoPosition(shoulder_servo,shoulder_pos);
            //Serial.println("5");
            //delay(100);
        }
        if(flag==6){
            elbow_pos+=1;
            increaseServoPosition(elbow_servo,elbow_pos);
            //Serial.println("6");
            //delay(100);
        }
        if(flag==7){
            elbow_pos-=1;
            decreaseServoPosition(elbow_servo,elbow_pos);
            //Serial.println("7");
            //delay(100);
        } 
        if(flag==8){ //reset do braço
            //Serial.println("8"); 
            resetFunc();
            /*spin_pos=90;
            claw_pos=90;
            shoulder_pos=90;
            elbow_pos=90;
            spin_servo.write(90);
            delay(1000); 
            claw_servo.write(90);
            delay(1000);
            shoulder_servo.write(90);
            delay(1000);
            elbow_servo.write(90);
            delay(1000); 
            delay(100); */             
        } 
        else{
          flag=10;
        } 
        flag=10;   
}
