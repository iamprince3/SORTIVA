FUNCTION_BLOCK FB_Robot
VAR_INPUT
    Robot_ID       : UINT;
    Demo_Start     : BOOL;
    Demo_Reset     : BOOL;
    Duration_Ticks : UDINT := 20;
END_VAR

VAR_OUTPUT
    Data : ST_RobotData;
END_VAR

(* Virtual robot task-state demonstration *)

Data.Robot_ID := Robot_ID;

IF Demo_Reset THEN

    Data.Robot_State := E_RobotState.IDLE;
    Data.Elapsed_Ticks := 0;
    Data.Task_ID := 0;
    Data.Completed_Tasks := 0;

ELSE

    CASE Data.Robot_State OF

        E_RobotState.IDLE:

            IF Demo_Start THEN
                Data.Task_ID := UINT_TO_UDINT(Robot_ID);
                Data.Robot_State := E_RobotState.ASSIGNED;
            END_IF;

        E_RobotState.ASSIGNED:

            Data.Elapsed_Ticks := 0;
            Data.Robot_State := E_RobotState.EXECUTING;

        E_RobotState.EXECUTING:

            Data.Elapsed_Ticks :=
                Data.Elapsed_Ticks + UDINT#1;

            IF Data.Elapsed_Ticks >= Duration_Ticks THEN

                Data.Completed_Tasks :=
                    Data.Completed_Tasks + UDINT#1;

                Data.Robot_State :=
                    E_RobotState.COMPLETED;

            END_IF;

        E_RobotState.COMPLETED:

            (* Wait for next demonstration reset *)

        ELSE

            (* Other states reserved for future models *)

    END_CASE;

END_IF;
