<?php
// Real Kanboard methods, isolated collaborators. Each scenario is a separate process.
require '/tmp/kb/vendor/autoload.php';
use Kanboard\Model\TaskStatusModel;
use Kanboard\Model\SubtaskStatusModel;
use Pimple\Container;
final class Fixture {
    public array $events=[], $writes=[], $timers=[];
    public int $loginCalls=0;
    function __construct(public array $q){}
    function exists($id){return $this->q['exists'];}
    function table($name){return $this;}
    function eq($name,$id){return $this;}
    function update($data){unset($data['date_modification']);$this->writes[]=$data;return $this->q['save'];}
    function withParams($id,$params){return [$id,$params];}
    function push($job){$this->events[]=$job;}
    function getById($id){return ['id'=>$id,'user_id'=>$this->q['owner'],'task_id'=>19,'status'=>$this->q['old']];}
    function isLogged(){$this->loginCalls++;return $this->q['logged'];}
    function getId(){return 17;}
    function toggleTimer(...$args){$this->timers[]=$args;}
}
$q=json_decode(stream_get_contents(STDIN),true,512,JSON_THROW_ON_ERROR);
$c=new Container();
$f=new Fixture($q);
foreach(['db','taskFinderModel','queueManager','taskEventJob','userSession','subtaskModel','subtaskTimeTrackingModel'] as $key) $c[$key]=$f;
$xc=function_exists('xdebug_start_code_coverage') && in_array('coverage',xdebug_info('mode'));
if($xc) xdebug_start_code_coverage(XDEBUG_CC_UNUSED | XDEBUG_CC_DEAD_CODE | XDEBUG_CC_BRANCH_CHECK);
if($q['kind']==='task'){
    $obj=new TaskStatusModel($c);
    $method=new ReflectionMethod($obj,'changeStatus');
    $result=$method->invoke($obj,19,0,1700000000,'task.close');
}else{
    $obj=new SubtaskStatusModel($c);
    $method=new ReflectionMethod($obj,'toggleStatus');
    $result=$obj->toggleStatus(13);
}
$coverage=[];
if($xc){
    $raw=xdebug_get_code_coverage();
    xdebug_stop_code_coverage();
    $file=$raw[$method->getFileName()]??[];
    foreach(($file['lines']??[]) as $line=>$hit){
        if($line>=$method->getStartLine() && $line<=$method->getEndLine()) $coverage['lines'][$line]=$hit;
    }
    foreach(($file['functions']??[]) as $name=>$stats){
        if(str_ends_with($name,'->'.$method->getName()) || str_ends_with($name,'::'.$method->getName())) $coverage['function']=$stats;
    }
}
echo json_encode(['coverage'=>$coverage,'result'=>$result,'writes'=>$f->writes,'events'=>$f->events,'timers'=>$f->timers,'loginCalls'=>$f->loginCalls],JSON_THROW_ON_ERROR);
