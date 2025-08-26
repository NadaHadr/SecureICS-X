VAR
    run   : BOOL;
    fault : BOOL;
    open  : BOOL;
    close : BOOL;
END_VAR

(* Very small toy *)
IF run AND NOT fault THEN
    open := TRUE;
    close := FALSE;
ELSE
    open := FALSE;
    close := TRUE;
END_IF;
