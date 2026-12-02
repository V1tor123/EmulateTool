#MaxHotkeysPerInterval 5000
#IfWinActive, Roblox
setbatchlines, -1
setkeydelay, -1
setmousedelay, -1
sendmode, input
SystemTime()
{
    freq := 0, tick := 0
    If (!freq)
        DllCall("QueryPerformanceFrequency", "Int64*", freq)
    DllCall("QueryPerformanceCounter", "Int64*", tick)
    Return tick / freq * 1000
}
HyperSleep(value)
{
    s_begin_time := SystemTime()
    freq := 0, t_current := 0
    DllCall("QueryPerformanceFrequency", "Int64*", freq)
    s_end_time := (s_begin_time + value) * freq / 1000 
    While, (t_current < s_end_time)
    {
        If (s_end_time - t_current) > 20000
        {
            DllCall("Winmm.dll\timeBeginPeriod", UInt, 1)
            DllCall("Sleep", "UInt", 1)
            DllCall("Winmm.dll\timeEndPeriod", UInt, 1)
            DllCall("QueryPerformanceCounter", "Int64*", t_current)
        }
        Else
            DllCall("QueryPerformanceCounter", "Int64*", t_current)
    }
}

c::
{
send 55
HyperSleep(10)
click
HyperSleep(10)
send 2
HyperSleep(100)
send r
HyperSleep(400)
send 55
HyperSleep(10)
send r
HyperSleep(10)
send 4
HyperSleep(10)
click
return
}

x::
{
send 55
HyperSleep(10)
click
HyperSleep(20)
send 1
HyperSleep(10)
click
HyperSleep(10)
send 50
HyperSleep(320)
send r
HyperSleep(20)
return
}

~*/::Suspend on
~*enter::Suspend off
~*Esc::Suspend off
~*LButton::Suspend off