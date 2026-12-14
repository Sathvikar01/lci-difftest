sv-dflt: typed workflow_call input defaults

d00 number default Inf
d01 number default NaN
d02 number default ' 5'
d03 number default ${{ 5 }}
d04 number default ${{ '5' }}
d05 number default 1_000
d06 number default 0x10
d07 number default 0o17
d08 boolean default tRue
d09 boolean default 'true'
d10 boolean default ${{ 'true' }}
d11 boolean default ${{ true }}
d12 boolean default fAlse
d13 boolean default True
d14 string default ${{ 5 }}
d15 string default ${{ github.event_name }}
d16 string default 1e400
d17 string default ~
d18 string default 0x10
d19 string default 1.50
