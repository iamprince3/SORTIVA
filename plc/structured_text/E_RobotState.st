{attribute 'qualified_only'}
{attribute 'strict'}
TYPE E_RobotState :
(
    IDLE := 0,
    ASSIGNED := 1,
    EXECUTING := 2,
    COMPLETED := 3,
    WAITING := 4,
    CHARGING := 5,
    FAULTED := 6
);
END_TYPE

