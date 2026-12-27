<?php
// Bridge one request to the loopback-only server. Never emit credentials to the run log.
$q = json_decode(stream_get_contents(STDIN),true,512,JSON_THROW_ON_ERROR);
$h = ["Connection: close"];
if(isset($q['rpc'])){
    $h[] = 'Authorization: Basic '.base64_encode('jsonrpc:test');
    $h[] = 'Content-Type: application/json';
    $body = json_encode($q['rpc']);
} elseif(isset($q['form'])){
    $h[] = 'Content-Type: application/x-www-form-urlencoded';
    $body = http_build_query($q['form']);
}
if(!empty($q['cookie'])) $h[] = 'Cookie: '.$q['cookie'];
$opt=['method'=>isset($body)?'POST':'GET','header'=>$h,'ignore_errors'=>true,'timeout'=>12,'follow_location'=>0];
if(isset($body)) $opt['content']=$body;
$begin=hrtime(true);
$response=@file_get_contents("http://127.0.0.1:8088".$q['path'],false,stream_context_create(['http'=>$opt]));
$ms=(hrtime(true)-$begin)/1000000;
if($response===false){fwrite(STDERR,"Local HTTP transport failed");exit(2);}
echo json_encode([$http_response_header,$response,$ms],JSON_INVALID_UTF8_SUBSTITUTE);
