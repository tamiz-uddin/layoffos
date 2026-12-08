# Layoff OS: a one-liner in each new terminal instead of fish's welcome text.
# Silence it with `set -U fish_greeting ""`, or define your own fish_greeting
# function; /etc/layoffos/layoffos.conf [Personality] Humour=light or off
# silences it for everyone.
function fish_greeting --description 'Layoff OS one-liner'
    if set -q fish_greeting; and test -z "$fish_greeting"
        return
    end
    command -sq layoffos-quote; and layoffos-quote
end
