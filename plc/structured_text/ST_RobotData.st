TYPE ST_RobotData :
STRUCT
    Robot_ID        : UINT;
    Robot_State     : E_RobotState := E_RobotState.IDLE;

    Position_X      : REAL := 0.0;
    Position_Y      : REAL := 0.0;
    Orientation     : REAL := 0.0;

    Battery_SOC     : REAL := 100.0;

    Task_ID         : UDINT := 0;
    Completed_Tasks : UDINT := 0;

    Elapsed_Ticks   : UDINT := 0;
    Fault_Code      : UINT := 0;
END_STRUCT
END_TYPE

