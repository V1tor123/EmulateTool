#MaxHotkeysPerInterval 5000
#IfWinActive, Roblox
setbatchlines, -1
setkeydelay, -1
setmousedelay, -1
sendmode, input
global toggle := false
SetTimer autoclick, 2

autoclick() {
if (toggle) {
    Mouseclick
    }
}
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
send 36
toggle := true
click
HyperSleep(200)
send 3
HyperSleep(30)
send 5
HyperSleep(100)
send 2
HyperSleep(20)
Click
HyperSleep(370)
toggle := false
send 111
return
}

~*X::
{
send 8
HyperSleep(20)
click
HyperSleep(20)
send 9
HyperSleep(20)
click
return
}

z::
{
toggle := true
send 33
HyperSleep(10)
sendinput {LButton}
HyperSleep(220)
send 2
HyperSleep(20)
sendinput {LButton}
HyperSleep(20)
send {=}
HyperSleep(10)
sendinput {LButton}
HyperSleep(40)
send 3
HyperSleep(10)
Click
HyperSleep(20)
send 6
HyperSleep(10)
sendinput {LButton}
HyperSleep(350)
toggle := false
send 11111
return
}


~*/::Suspend on
~*enter::Suspend off
~*Esc::Suspend off
~*LButton::Suspend off