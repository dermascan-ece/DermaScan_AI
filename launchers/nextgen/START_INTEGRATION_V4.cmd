@echo off
setlocal
set "ROOT=%~dp0..\.."
set "DERMASCAN_RESEARCH_AUDIENCE=p2"
set "DERMASCAN_DATA_HOME=%ROOT%"
set "DERMASCAN_RESEARCH_STATE=%ROOT%\.runtime\research-integration"
pushd "%ROOT%"
python scripts\start-research-service.py api --code "%ROOT%" --data "%ROOT%" --port 8580
popd
endlocal
