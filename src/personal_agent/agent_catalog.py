"""Hermes' own registries and per-profile connector authentication."""

import json
import os
import re
import subprocess

from .agent_workbench import add_plugin, hermes_config, required, slug, workbench
from .knowledge import scrub
from .setup_wizard import private_json
from .voice_common import HERMES_HOME, find_hermes


FEATURED = {
    'vidiq': {
        'name':'vidIQ', 'url':'https://mcp.vidiq.com/mcp', 'auth':'oauth',
        'description':'YouTube tahlili, kalit so‘zlar, trendlar va kanal statistikasi.',
        'source':'https://vidiq.com/mcp/',
    },
    'higgsfield': {
        'name':'Higgsfield', 'url':'https://mcp.higgsfield.ai/mcp', 'auth':'oauth',
        'description':'Higgsfield hisobingiz orqali rasm va video yaratish.',
        'source':'https://higgsfield.ai/mcp',
    },
    'github': {
        'name':'GitHub', 'url':'https://api.githubcopilot.com/mcp/', 'auth':'token',
        'description':'Repozitoriylar, fayllar, issue va pull requestlar bilan ishlash.',
        'source':'https://github.com/github/github-mcp-server',
    },
    'notion': {
        'name':'Notion', 'url':'https://mcp.notion.com/mcp', 'auth':'oauth',
        'description':'Notion sahifalari va bazalarini o‘qish, yaratish va yangilash.',
        'source':'https://developers.notion.com/docs/mcp',
    },
    'canva': {
        'name':'Canva', 'url':'https://mcp.canva.com/mcp', 'auth':'oauth',
        'description':'Canva dizaynlarini yaratish, qidirish va tahrirlash.',
        'source':'https://www.canva.dev/docs/mcp/',
    },
    'todoist': {
        'name':'Todoist', 'url':'https://ai.todoist.net/mcp', 'auth':'oauth',
        'description':'Todoist vazifalari va loyihalarini boshqarish.',
        'source':'https://www.todoist.com/help/articles/todoist-mcp-server',
    },
    'supabase': {
        'name':'Supabase', 'url':'https://mcp.supabase.com/mcp', 'auth':'oauth',
        'description':'Supabase loyihalaridagi baza, auth va fayllar bilan ishlash.',
        'source':'https://supabase.com/docs/guides/ai-tools/mcp',
    },
}

# Keyless reference servers from Hermes' MCP catalog; each is added once, so an owner's removal sticks.
DEFAULT_CONNECTORS = {
    'context7':'https://mcp.context7.com/mcp',
    'deepwiki':'https://mcp.deepwiki.com/mcp',
    'microsoft-learn':'https://learn.microsoft.com/api/mcp',
    'wolfram':'https://agenttools.wolfram.com/mcp',
}


def ensure_default_connectors():
    marker = HERMES_HOME / 'a01-default-connectors.json'
    added = set(json.loads(marker.read_text(encoding='utf-8'))) if marker.is_file() else set()
    missing = [name for name in DEFAULT_CONNECTORS if name not in added]
    if not missing:
        return
    configured = {row['name'] for row in workbench()['plugins']}
    for name in missing:
        if name not in configured:
            add_plugin({'name':name, 'url':DEFAULT_CONNECTORS[name]})
        added.add(name)
    private_json(marker, sorted(added))


PENDING = 'a01-dependencies-pending'
DEPENDENCY_ATTEMPTS = 3


def install_pending_dependencies():
    """Run before A01 starts Hermes; gives up after a few failed starts so offline launches stay fast."""
    pending = HERMES_HOME / PENDING
    if not pending.is_file():
        return
    tries = int(pending.read_text() or 0)
    if tries >= DEPENDENCY_ATTEMPTS:
        pending.unlink()
        return
    pending.write_text(str(tries + 1))
    cli('pm', 'install', timeout=900)
    pending.unlink()


def cli(*args, timeout=65, stdin=None):
    env = dict(os.environ, HERMES_HOME=str(HERMES_HOME), PYTHONUTF8='1',
               PYTHONIOENCODING='utf-8', NO_COLOR='1', COLUMNS='140')
    try:
        result = subprocess.run(
            [str(find_hermes()), *args], env=env, input=stdin,
            **({'stdin':subprocess.DEVNULL} if stdin is None else {}),
            text=True, encoding='utf-8', errors='replace', capture_output=True, timeout=timeout,
            creationflags=subprocess.CREATE_NO_WINDOW if os.name == 'nt' else 0,
        )
    except FileNotFoundError:
        raise ValueError('Avval A01 sozlamalarida Hermes’ni tayyorlang.') from None
    except subprocess.TimeoutExpired:
        raise ValueError('Hermes amali vaqtida yakunlanmadi. Ulanish holatini tekshiring.') from None
    output = result.stdout
    if result.returncode:
        raise ValueError(scrub((result.stderr or output)[-1800:]).strip() or 'Hermes amalni yakunlamadi.')
    return output


def json_output(*args):
    output = cli(*args)
    for match in re.finditer(r'^\s*[\[{]', output, re.M):
        try:
            return json.JSONDecoder().raw_decode(output[match.start():].lstrip())[0]
        except ValueError:
            continue
    raise ValueError('Hermes katalogidan natija olinmadi.')


def search(data):
    group = data.get('group')
    query = str(data.get('query','')).strip()[:120]
    if group == 'skills':
        if not query:
            return {'rows':[]}
        items = json_output('skills','search','--limit','24','--json','--',query)
        return {'rows':[{'id':row['identifier'], 'name':row['name'],
                         'description':row.get('description',''), 'source':row.get('source',''),
                         'tier':row.get('trust_level','')} for row in items[:24]]}
    if group == 'plugins':
        items = json_output('plugins','search','--json','--',query).get('results',[])
        rows = [{'id':row['name'], 'name':row.get('title') or row['name'],
                         'description':row.get('description','')[:1600], 'source':row.get('repo',''),
                         'tier':row.get('tier',''), 'requires':row.get('capabilities',{}).get('requires_env',[])}
                for row in items[:30]]
        if query:
            rows = [{**row,'id':name,'connector':True} for name,row in FEATURED.items()
                    if query.casefold() in row['name'].casefold()] + rows
        return {'rows':rows}
    if group != 'connectors':
        raise ValueError('Katalog turini tanlang.')
    configured = {entry['name'] for entry in workbench()['plugins']}
    featured = [{'id':name, **row, 'featured':True, 'configured':name in configured} for name,row in FEATURED.items()]
    rows = featured[:]
    failures = ''
    try:
        for line in cli('mcp','catalog', timeout=25).splitlines():
            match = re.match(r'^  ([a-z0-9_-]+)\s{2,}(.+?)\s{2,}(.+)$', line)
            if not match:
                continue
            name,state,description = match.groups()
            if name in FEATURED or name in ('name','install'):
                continue
            rows.append({'id':name,'name':name,'description':description,
                         'configured':name in configured,'state':state})
    except ValueError as error:
        failures = str(error)
    return {'rows':[row for row in rows if query.casefold() in
                    (row['name']+' '+row.get('description','')).casefold()][:65], 'note':failures}


def install(data):
    group = data.get('group')
    source = required(data, 'id', 600)
    if source.startswith('-') or any(c.isspace() for c in source):
        raise ValueError('Katalog nomi yoki GitHub havolasini tekshiring.')
    if group == 'skills':
        output = cli('skills','install','--yes','--',source, timeout=160)
    elif group == 'plugins':
        output = cli('plugins','install','--yes-deps','--no-enable','--',source, timeout=180)
        # A running Hermes locks its packages on Windows; the launcher installs them before the next start.
        (HERMES_HOME / PENDING).write_text('0')
        output += '\nKutubxonalari keyingi ishga tushishda o‘rnatiladi: A01 ni qayta ishga tushiring.'
    elif group == 'connectors':
        name = slug({'name':source})
        preset = FEATURED.get(name)
        if preset:
            entry = {'name':name, **{key:preset[key] for key in ('url','auth')}, 'token':data.get('token')}
            _, _, config = hermes_config()
            previous = (config.get('mcp_servers') or {}).get(name)
            if not previous:
                add_plugin(entry)
            elif previous.get('url','').rstrip('/') != entry['url'].rstrip('/'):
                raise ValueError('Bu nom boshqa MCP serverga band.')
            elif preset['auth']=='token':
                from .agent_workbench import save_mcp_token
                save_mcp_token(name, data.get('token'))
            output = reauthenticate({'name':name, 'test':preset['auth'] != 'oauth'})['message']
        else:
            output = cli('mcp','install',name, timeout=180)
            if not any(row['name']==name for row in workbench()['plugins']):
                raise ValueError(scrub(output[-1700:]).strip() or 'Connector konfiguratsiyaga qo‘shilmadi.')
    else:
        raise ValueError('Katalog turini tanlang.')
    return {'message':scrub(output[-2200:]).strip() or 'Hermes amali yakunlandi.'}


def reauthenticate(data):
    name = slug(data)
    _, _, config = hermes_config()
    record = (config.get('mcp_servers') or {}).get(name)
    if not record:
        raise ValueError('MCP serveri topilmadi.')
    action = 'test' if data.get('test') or record.get('auth') != 'oauth' else 'reauth'
    output = cli('mcp',action,name,timeout=210 if action=='reauth' else 55)
    return {'message':scrub(output[-2100:]).strip() or 'MCP tekshiruvi yakunlandi.'}


def installed_plugins():
    rows = json_output('plugins','list','--user','--json')
    return {'rows':rows if isinstance(rows,list) else rows.get('plugins',[])}


def set_plugin(data):
    name = slug(data)
    action = 'enable' if data.get('enabled') is True else 'disable'
    return {'message':scrub(cli('plugins',action,name,timeout=60)[-1800:]).strip()}
