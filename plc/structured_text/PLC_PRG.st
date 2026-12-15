PROGRAM PLC_PRG
VAR
    (* Existing communication interface *)

    System_Ready       : BOOL := FALSE;
    PLC_Heartbeat      : UDINT := 0;
    Python_Heartbeat   : UDINT := 0;
    Test_Input         : DINT := 0;
    Test_Output        : DINT := 0;
    Interface_Version  : UINT := 1;
    Fleet_Size         : UINT := 6;

    (* Modular virtual fleet *)

    Fleet              : ARRAY[1..6] OF FB_Robot;
    Fleet_Data         : ARRAY[1..6] OF ST_RobotData;

    Demo_Start         : BOOL := TRUE;
    Demo_Reset         : BOOL := FALSE;

    Active_Robots      : UINT;
    Completed_Robots   : UINT;
    Total_Tasks        : UDINT;

    i                  : INT;
	    Task_Manager : FB_TaskManager;

    Test_Candidates : ARRAY[1..6] OF ST_RobotData;

    Selected_AMR : UINT;
    Eligible_AMRs : UINT;
    Pickup_Distance : REAL;
    Task_Assignment_OK : BOOL;

    M07_Test_Pass : BOOL;
    k : INT;
	    Traffic_A : FB_TrafficManager;
    Traffic_B : FB_TrafficManager;
    Traffic_C : FB_TrafficManager;

    Grid_Current : ARRAY[1..6] OF UINT :=
        [1, 2, 3, 4, 5, 6];

    Grid_Request_A : ARRAY[1..6] OF UINT :=
        [2, 1, 9, 9, 0, 0];

    Grid_Request_B : ARRAY[1..6] OF UINT :=
        [2, 3, 1, 0, 0, 0];

    Grid_Request_C : ARRAY[1..6] OF UINT :=
        [2, 7, 0, 0, 0, 0];

    M08_Test_A : BOOL;
    M08_Test_B : BOOL;
    M08_Test_C : BOOL;

    M08_Test_Pass : BOOL;
	    Battery_A : FB_BatteryManager;
    Battery_B : FB_BatteryManager;
    Battery_C : FB_BatteryManager;
    Battery_D : FB_BatteryManager;
    Battery_E : FB_BatteryManager;

    M09_Test_A : BOOL;
    M09_Test_B : BOOL;
    M09_Test_C : BOOL;
    M09_Test_D : BOOL;
    M09_Test_E : BOOL;

    M09_Test_Pass : BOOL;

    PLC_Engineering_Ready : BOOL;
END_VAR

(* Communication foundation *)

System_Ready := TRUE;

IF PLC_Heartbeat >= UDINT#1000000 THEN
    PLC_Heartbeat := UDINT#0;
ELSE
    PLC_Heartbeat := PLC_Heartbeat + UDINT#1;
END_IF;

Test_Output := Test_Input + DINT#100;


(* Reset fleet statistics each scan *)

Active_Robots := 0;
Completed_Robots := 0;
Total_Tasks := 0;


(* Execute six reusable virtual robot instances *)

FOR i := 1 TO 6 DO

    Fleet[i](
        Robot_ID := INT_TO_UINT(i),
        Demo_Start := Demo_Start,
        Demo_Reset := Demo_Reset,
        Duration_Ticks :=
            UDINT#20 + INT_TO_UDINT(i) * UDINT#5
    );

    Fleet_Data[i] := Fleet[i].Data;


    (* Fleet statistics *)

    IF Fleet_Data[i].Robot_State =
        E_RobotState.EXECUTING THEN

        Active_Robots :=
            Active_Robots + UINT#1;

    END_IF;


    IF Fleet_Data[i].Robot_State =
        E_RobotState.COMPLETED THEN

        Completed_Robots :=
            Completed_Robots + UINT#1;

    END_IF;


    Total_Tasks :=
        Total_Tasks + Fleet_Data[i].Completed_Tasks;

END_FOR;
(* M07 - Deterministic virtual test scenario *)

FOR k := 1 TO 6 DO

    Test_Candidates[k].Robot_ID :=
        INT_TO_UINT(k);

    Test_Candidates[k].Robot_State :=
        E_RobotState.IDLE;

    Test_Candidates[k].Position_X :=
        INT_TO_REAL(k) * 2.0;

    Test_Candidates[k].Position_Y := 0.0;

    Test_Candidates[k].Battery_SOC := 100.0;

    Test_Candidates[k].Fault_Code := 0;

END_FOR;


(* Simulated low battery condition *)

Test_Candidates[3].Battery_SOC := 15.0;


(* Evaluate simulated pickup request *)

Task_Manager(
    Candidates := Test_Candidates,
    Pickup_X := 6.0,
    Pickup_Y := 0.0,
    Min_SOC := 30.0
);


Selected_AMR :=
    Task_Manager.Selected_Robot;

Eligible_AMRs :=
    Task_Manager.Eligible_Robots;

Pickup_Distance :=
    Task_Manager.Best_Distance;

Task_Assignment_OK :=
    Task_Manager.Assignment_OK;


(* Automated assertion *)

M07_Test_Pass :=
    (Selected_AMR = UINT#2)
    AND (Eligible_AMRs = UINT#5)
    AND (Pickup_Distance = 2.0)
    AND Task_Assignment_OK;
	(* M08 - Automated traffic test scenarios *)

Traffic_A(
    Current_Cell := Grid_Current,
    Requested_Cell := Grid_Request_A
);

Traffic_B(
    Current_Cell := Grid_Current,
    Requested_Cell := Grid_Request_B
);

Traffic_C(
    Current_Cell := Grid_Current,
    Requested_Cell := Grid_Request_C
);


(* Test A: Vertex conflict and two-robot cycle *)

M08_Test_A :=
    (Traffic_A.Vertex_Conflicts = UINT#1)
    AND (Traffic_A.Edge_Conflicts = UINT#1)
    AND (Traffic_A.Circular_Robots = UINT#2)
    AND Traffic_A.Circular_Wait;


(* Test B: Three-robot circular wait *)

M08_Test_B :=
    (Traffic_B.Vertex_Conflicts = UINT#0)
    AND (Traffic_B.Edge_Conflicts = UINT#0)
    AND (Traffic_B.Circular_Robots = UINT#3)
    AND Traffic_B.Circular_Wait;


(* Test C: Non-circular waiting chain *)

M08_Test_C :=
    (Traffic_C.Vertex_Conflicts = UINT#0)
    AND (Traffic_C.Edge_Conflicts = UINT#0)
    AND (Traffic_C.Circular_Robots = UINT#0)
    AND (NOT Traffic_C.Circular_Wait);


(* Overall validation *)

M08_Test_Pass :=
    M08_Test_A
    AND M08_Test_B
    AND M08_Test_C;
	(* M09 - Automated battery validation *)


(* TEST A: Normal discharge *)

Battery_A(
    SOC_In := 50.0,
    Capacity_Wh := 100.0,
    Discharge_Power_W := 60.0,
    Delta_Time_s := 60.0,
    Charging_Mode := FALSE
);


(* TEST B: Normal charging *)

Battery_B(
    SOC_In := 50.0,
    Capacity_Wh := 100.0,
    Charging_Power_W := 120.0,
    Charging_Efficiency := 0.9,
    Delta_Time_s := 60.0,
    Charging_Mode := TRUE
);


(* TEST C: Upper SOC boundary *)

Battery_C(
    SOC_In := 99.0,
    Capacity_Wh := 100.0,
    Charging_Power_W := 120.0,
    Delta_Time_s := 600.0,
    Charging_Mode := TRUE
);


(* TEST D: Lower SOC boundary *)

Battery_D(
    SOC_In := 1.0,
    Capacity_Wh := 100.0,
    Discharge_Power_W := 60.0,
    Delta_Time_s := 600.0,
    Charging_Mode := FALSE
);


(* TEST E: Invalid model capacity *)

Battery_E(
    SOC_In := 50.0,
    Capacity_Wh := 0.0
);


(* Mathematical assertions *)

M09_Test_A :=
    Battery_A.Model_Valid
    AND (ABS(Battery_A.SOC_Out - 49.0) < 0.001)
    AND (ABS(Battery_A.Energy_Change_Wh + 1.0) < 0.001);

M09_Test_B :=
    Battery_B.Model_Valid
    AND (ABS(Battery_B.SOC_Out - 51.8) < 0.001);

M09_Test_C :=
    Battery_C.Model_Valid
    AND Battery_C.Fully_Charged
    AND (Battery_C.SOC_Out = 100.0);

M09_Test_D :=
    Battery_D.Model_Valid
    AND Battery_D.Battery_Empty
    AND Battery_D.Charging_Request
    AND (Battery_D.SOC_Out = 0.0);

M09_Test_E :=
    NOT Battery_E.Model_Valid;


(* Complete battery validation *)

M09_Test_Pass :=
    M09_Test_A
    AND M09_Test_B
    AND M09_Test_C
    AND M09_Test_D
    AND M09_Test_E;


(* Combined PLC demonstration readiness *)

PLC_Engineering_Ready :=
    (Completed_Robots = UINT#6)
    AND (Total_Tasks = UDINT#6)
    AND M07_Test_Pass
    AND M08_Test_Pass
    AND M09_Test_Pass;
