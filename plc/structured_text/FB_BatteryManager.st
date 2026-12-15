FUNCTION_BLOCK FB_BatteryManager
VAR_INPUT
    SOC_In              : LREAL;
    Capacity_Wh         : LREAL := 100.0;
    Discharge_Power_W   : LREAL := 60.0;
    Charging_Power_W    : LREAL := 120.0;
    Delta_Time_s        : LREAL := 0.1;
    Charging_Efficiency : LREAL := 0.9;
    Charging_Mode       : BOOL := FALSE;
END_VAR

VAR_OUTPUT
    SOC_Out          : LREAL;
    Energy_Change_Wh : LREAL;

    Charging_Request : BOOL;
    Fully_Charged    : BOOL;
    Battery_Empty    : BOOL;
    Model_Valid      : BOOL;
END_VAR

VAR
    Energy_Delta : LREAL;
END_VAR

(* M09 - Virtual battery energy model *)

SOC_Out := 0.0;
Energy_Change_Wh := 0.0;

Charging_Request := FALSE;
Fully_Charged := FALSE;
Battery_Empty := FALSE;


(* Validate mathematical inputs *)

Model_Valid :=
    (Capacity_Wh > 0.0)
    AND (Delta_Time_s >= 0.0)
    AND (SOC_In >= 0.0)
    AND (SOC_In <= 100.0)
    AND (Discharge_Power_W >= 0.0)
    AND (Charging_Power_W >= 0.0)
    AND (Charging_Efficiency > 0.0)
    AND (Charging_Efficiency <= 1.0);


IF Model_Valid THEN

    IF Charging_Mode THEN

        Energy_Delta :=
            Charging_Power_W
            * Charging_Efficiency
            * Delta_Time_s
            / 3600.0;

    ELSE

        Energy_Delta :=
            -Discharge_Power_W
            * Delta_Time_s
            / 3600.0;

    END_IF;


    (* State of charge calculation *)

    SOC_Out :=
        SOC_In
        + (Energy_Delta / Capacity_Wh) * 100.0;


    (* Enforce mathematical boundaries *)

    IF SOC_Out > 100.0 THEN

        SOC_Out := 100.0;

    ELSIF SOC_Out < 0.0 THEN

        SOC_Out := 0.0;

    END_IF;


    (* Actual change in stored energy *)

    Energy_Change_Wh :=
        (SOC_Out - SOC_In)
        * Capacity_Wh / 100.0;


    (* Virtual battery decisions *)

    Charging_Request := SOC_Out <= 30.0;

    Fully_Charged := SOC_Out >= 100.0;

    Battery_Empty := SOC_Out <= 0.0;

END_IF;
