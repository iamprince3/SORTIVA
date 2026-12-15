FUNCTION_BLOCK FB_TrafficManager
VAR_INPUT
    Current_Cell   : ARRAY[1..6] OF UINT;
    Requested_Cell : ARRAY[1..6] OF UINT;
END_VAR

VAR_OUTPUT
    Vertex_Conflicts : UINT;
    Edge_Conflicts   : UINT;
    Circular_Robots  : UINT;

    Conflict_Detected : BOOL;
    Circular_Wait     : BOOL;
END_VAR

VAR
    Wait_For : ARRAY[1..6] OF INT;

    a      : INT;
    b      : INT;
    step   : INT;
    cursor : INT;
END_VAR

(* M08 - Virtual warehouse traffic analysis *)

Vertex_Conflicts := 0;
Edge_Conflicts := 0;
Circular_Robots := 0;

Conflict_Detected := FALSE;
Circular_Wait := FALSE;


(* Initialize wait-for graph *)

FOR a := 1 TO 6 DO
    Wait_For[a] := 0;
END_FOR;


(* Detect vertex and edge conflicts *)

FOR a := 1 TO 5 DO

    FOR b := a + 1 TO 6 DO

        IF (Requested_Cell[a] > 0)
            AND (Requested_Cell[b] > 0) THEN

            IF Requested_Cell[a] =
                Requested_Cell[b] THEN

                Vertex_Conflicts :=
                    Vertex_Conflicts + UINT#1;

            END_IF;

            IF (Requested_Cell[a] = Current_Cell[b])
                AND
                (Requested_Cell[b] = Current_Cell[a]) THEN

                Edge_Conflicts :=
                    Edge_Conflicts + UINT#1;

            END_IF;

        END_IF;

    END_FOR;

END_FOR;


(* Construct virtual wait-for graph *)

FOR a := 1 TO 6 DO

    IF Requested_Cell[a] > 0 THEN

        FOR b := 1 TO 6 DO

            IF (a <> b)
                AND
                (Requested_Cell[a] = Current_Cell[b]) THEN

                Wait_For[a] := b;

            END_IF;

        END_FOR;

    END_IF;

END_FOR;


(* Identify circular waiting participants *)

FOR a := 1 TO 6 DO

    cursor := a;

    FOR step := 1 TO 6 DO

        IF cursor = 0 THEN
            EXIT;
        END_IF;

        cursor := Wait_For[cursor];

        IF cursor = a THEN

            Circular_Robots :=
                Circular_Robots + UINT#1;

            EXIT;

        END_IF;

    END_FOR;

END_FOR;


Conflict_Detected :=
    (Vertex_Conflicts > 0)
    OR (Edge_Conflicts > 0);

Circular_Wait := Circular_Robots > 0;
