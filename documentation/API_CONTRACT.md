# CyberGuard AI — API Contract (v1)

Base: `http://localhost:8000/api/v1`  ·  Auth: `Authorization: Bearer <access_token>`
Roles: `Administrator`, `Analyst`, `Viewer`. Errors: `{"detail": "..."}`.

## Auth
- POST /auth/register {email,password,full_name} -> {user, access_token, refresh_token}
- POST /auth/login {email,password} -> {user, access_token, refresh_token}
- POST /auth/refresh {refresh_token} -> {access_token, refresh_token}
- POST /auth/logout -> {ok:true}
- GET  /auth/me -> user {id,email,full_name,role,is_active,created_at}
- PATCH /auth/me {full_name} -> user
- POST /auth/change-password {current_password,new_password} -> {ok:true}

## Dashboard / health
- GET /dashboard/summary?days=30 -> {total_records,benign,bot,anomalies,risk_distribution:{low,medium,high,critical},
  recent_events:[event], model_health:{...}, system_health:{...}, activity:[{date,count}],
  classification_distribution:[{label,count}], feature_importance:[{feature,importance}],
  recent_investigations:[investigation], sample_data_label:str}
- GET /health -> {status,database,redis,model,version,uptime_seconds}
- GET /health/system -> {status,checks:{database,redis,model,storage},counts:{...}}

## Traffic analysis
- POST /analysis/upload (multipart file) -> session {id,filename,row_count,columns,preview:[row],status,...}
  Runs classification+anomaly+rules+risk per row (capped rows, documented).
- GET /analysis/sessions?search=&page=&page_size= -> {items:[session],total}
- GET /analysis/sessions/{id} -> session + summary {benign,bot,anomalies,risk_distribution}
- GET /analysis/sessions/{id}/records?search=&label=&anomaly=&sort=&page=&page_size= -> {items:[record],total}
  record: {id,session_id,row_index,features:{},prediction:{label,confidence,engine},
           anomaly:{is_anomaly,score,engine,explanation},rules:[{rule,description,severity}],
           risk:{score,level,factors:[{factor,points,detail}]}}
- GET /analysis/sessions/{id}/export.csv -> CSV download
- POST /analysis/predict {features:{...}} -> single-record multi-engine result (same record shape, unsaved or saved session-less)
- GET /analysis/sample-csv -> downloadable sample CSV

## Events
- GET /events?search=&type=&severity=&status=&date_from=&date_to=&sort=&page=&page_size= -> {items,total}
- GET /events/{id} -> event {id,timestamp,event_type,source,severity,status,session_id,investigation_id,detail}
- PATCH /events/{id} {status} -> event (Analyst+)

## Investigations
- GET /investigations?search=&status=&page= -> {items,total}
- POST /investigations {title,description,severity,session_id?} -> investigation
- GET /investigations/{id} -> investigation + notes[] + linked session summary
- PATCH /investigations/{id} {title?,description?,status?,severity?,recommendations?} -> investigation
- POST /investigations/{id}/notes {body} -> note
- POST /investigations/{id}/attach {session_id} -> investigation
- GET /investigations/{id}/report.pdf | .docx -> download

## AI assistant / RAG / knowledge
- POST /assistant/chat {message,session_id?,investigation_id?} -> {answer,sources:[{title,source,url}],engine:"gemini"|"extractive-fallback",disclaimer}
- GET /knowledge/articles?search=&category= -> {items:[{slug,title,category,summary,references:[{name,url}]}]}
- GET /knowledge/articles/{slug} -> article {slug,title,category,body,references}

## Anomaly
- GET /anomaly/summary?days=30 -> {total,anomalous,trend:[{date,anomalies,total}],recent:[record-lite],note}
- GET /anomaly/config -> {contamination,note} ; PUT /anomaly/config {contamination} (Administrator)

## Models
- GET /models -> {items:[model_version]}
- GET /models/current -> {version,algorithm,labels,features,metrics:{accuracy,precision,recall,f1,confusion_matrix},feature_importance,dataset,limitations,trained_at,status}
- POST /models/train (Administrator) -> retrains on simulated sample, returns model info

## Reports
- GET /reports -> {items:[report]}
- POST /reports {session_id,format:"pdf"|"docx",title?} -> report {id,...download_url}
- GET /reports/{id}/download -> file
- GET /reports/academic/pdf | /reports/academic/docx -> generated academic report file if present else 404 with detail

## Notifications / admin
- GET /notifications -> {items:[{id,title,body,is_read,created_at}]}
- POST /notifications/{id}/read -> {ok:true}
- GET /admin/users (Administrator) -> {items:[user]}
- PATCH /admin/users/{id} {role?,is_active?} (Administrator) -> user
- GET /admin/audit-logs (Administrator) -> {items:[{id,user_email,action,detail,created_at}]}
- GET /admin/stats (Administrator) -> counts

## WebSocket
- WS /ws/events?token=<access_token> -> JSON events {type:"analysis"|"health"|"model"|"alert"|"hello",message,data,timestamp}
  Labelled application-event stream / simulation. Not live packet capture.

Feature set (CIC-IDS2017-style, numeric): Flow Duration, Total Fwd Packets, Total Backward Packets,
Total Length of Fwd Packets, Total Length of Bwd Packets, Flow Bytes/s, Flow Packets/s,
Flow IAT Mean, Fwd IAT Mean, Bwd IAT Mean, Packet Length Mean, Packet Length Std,
SYN Flag Count, ACK Flag Count, PSH Flag Count, RST Flag Count, Average Packet Size,
Init_Win_bytes_forward, Init_Win_bytes_backward, Active Mean, Idle Mean.
CSV upload maps common CIC-IDS2017 header variants (trimmed, case-insensitive) to these.
