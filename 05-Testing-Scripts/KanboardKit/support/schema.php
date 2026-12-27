<?php
$db=new PDO('sqlite:data/db.sqlite');
$db->exec('PRAGMA query_only=ON');
$out=['integrity'=>$db->query('PRAGMA integrity_check')->fetchColumn()];
foreach(['users','projects','tasks','subtasks'] as $t){
   $out[$t]=$db->query("PRAGMA table_info($t)")->fetchAll(PDO::FETCH_ASSOC);
}
if(isset($argv[1])){
   $s=$db->prepare('SELECT id, title, project_id, is_active FROM tasks WHERE id=?');
   $s->execute([(int)$argv[1]]);
   $out['row']=$s->fetch(PDO::FETCH_ASSOC);
}
echo json_encode($out);
