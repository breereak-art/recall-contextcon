"""Single-command entry point for a Meko proof. Only installs the SDK if absent."""
import sys,os,subprocess,venv,importlib.metadata
from pathlib import Path
def main():
    os.chdir(Path(__file__).resolve().parent)
    if sys.argv[1:] not in (['cloud'],['local'],['browser']):
        sys.exit('Choose python verify.py browser, python verify.py cloud or python verify.py local. Read README first.')
    mode=sys.argv[1]
    if not sys.stdin.isatty():sys.exit('Use an interactive terminal for local approval.')
    from audit import RULE
    print(RULE)
    print('Send 31 synthetic turns to Meko '+mode+' and run the sandbox ledger. No real payments.')
    print('Use a dedicated test datapack. Check free quota before approving.')
    if input('Type APPROVE to continue: ').strip()!='APPROVE':sys.exit('No writes requested.')
    exe=sys.executable
    try:ready=importlib.metadata.version('mcp')=='1.29.0'
    except importlib.metadata.PackageNotFoundError:ready=False
    if ready:
        try:importlib.metadata.version('socksio')
        except importlib.metadata.PackageNotFoundError:ready=False
    if not ready:
        env=Path('.recall-sdk')
        exe=str(env/('Scripts/python.exe' if os.name=='nt' else 'bin/python'))
        if not Path(exe).exists():venv.create(env,with_pip=True)
        subprocess.run([exe,'-m','pip','install','--disable-pip-version-check','mcp==1.29.0','socksio==1.0.0'],check=True)
    child=dict(os.environ,RECALL_TARGET=mode)
    if mode=='browser':
        child.pop('MEKO_TOKEN',None)
        child.pop('MEKO_PACK',None)
        print('Opening the official Meko sign-in in your local browser. Return here for the datapack UUID.',flush=True)
        sys.exit(subprocess.call([exe,'signin.py'],env=child))
    if mode=='local':
        child.pop('MEKO_TOKEN',None)
        child.pop('MEKO_PACK',None)
        try:child['MEKO_TOKEN']=subprocess.check_output(['meko','token'],text=True,timeout=10).strip()
        except (OSError,subprocess.SubprocessError):sys.exit('Start Meko locally and confirm meko is on PATH.')
        if not child['MEKO_TOKEN']:sys.exit('Missing local Meko token.')
    sys.exit(subprocess.call([exe,'verify_context.py','--approve-synthetic'],env=child))
if __name__=='__main__':main()
