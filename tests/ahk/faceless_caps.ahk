#maxhotkeysperinterval 100141040142014
#IfWinActive Roblox
CAPSLOCK::
SendInput, {3 down}
SendInput, {3 up}
SendInput, {3 down}
SendInput, {3 up}
Sleep(242)
SendInput, {4 down}
SendInput, {4 up}
Sleep(91)
SendInput, {7 down}
SendInput, {7 up}
Sleep(71)
SendInput, {3 down}
SendInput, {3 up}
Sleep(71)
SendInput {= down}
SendInput {= up}
Sleep(385)
SendInput, {2 down}
SendInput, {2 up}
return

Sleep(s)
{
    SetBatchLines, -1
    DllCall("QueryPerformanceFrequency", "Int64*", freq)
    DllCall("QueryPerformanceCounter", "Int64*", CounterBefore)
    While (((counterAfter - CounterBefore) / freq * 1000) < s)
        DllCall("QueryPerformanceCounter", "Int64*", CounterAfter)
    return ((counterAfter - CounterBefore) / freq * 1000)
}

~/::Suspend on
~Enter::Suspend off
~Esc::Suspend off
~LButton::Suspend off
#If