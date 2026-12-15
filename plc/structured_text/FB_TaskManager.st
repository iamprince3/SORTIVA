FUNCTION_BLOCK FB_TaskManager
VAR_INPUT
    Candidates : ARRAY[1..6] OF ST_RobotData;
    Pickup_X   : REAL;
    Pickup_Y   : REAL;
    Min_SOC    : REAL := 30.0;
END_VAR

VAR_OUTPUT
    Selected_Robot  : UINT;
    Eligible_Robots : UINT;
    Best_Distance   : REAL;
    Assignment_OK   : BOOL;
END_VAR

VAR
    j        : INT;
    Distance : REAL;
END_VAR

(* M07 - Virtual fleet task selection *)

Selected_Robot := 0;
Eligible_Robots := 0;
Best_Distance := 0.0;
Assignment_OK := FALSE;

FOR j := 1 TO 6 DO

    IF (Candidates[j].Robot_State = E_RobotState.IDLE)
        AND (Candidates[j].Battery_SOC >= Min_SOC)
        AND (Candidates[j].Fault_Code = 0) THEN

        Eligible_Robots :=
            Eligible_Robots + UINT#1;

        Distance :=
            ABS(Candidates[j].Position_X - Pickup_X)
            +
            ABS(Candidates[j].Position_Y - Pickup_Y);

        IF (NOT Assignment_OK)
            OR (Distance < Best_Distance) THEN

            Best_Distance := Distance;

            Selected_Robot :=
                Candidates[j].Robot_ID;

            Assignment_OK := TRUE;

        END_IF;

    END_IF;

END_FOR;
