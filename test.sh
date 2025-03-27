coverage run --source IM_project,user,utils -m pytest --keepdb --junit-xml=xunit-reports/xunit-result.xml
ret=$?
coverage xml -o coverage-reports/coverage.xml
coverage report
exit $ret