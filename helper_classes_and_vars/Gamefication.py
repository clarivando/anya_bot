from helper_classes_and_vars.Student import Student

import requests

class Gamefication:
        oa_pts = 3
        evaluete_oa_pts = 2
        index_pts = 1
        wrong_pts = 1
        easy_pts = 5
        medium_pts = 10
        difficult_pts = 15
        buff_multiplyer = 1.05
        debuff_hint = 0.6
        achivements = {
            1 : ("Sabe tudo sobre si",20),
            2 : ("Sua opinião importa", 15),
            3 : ("É um prodígio mesmo", 5),
            4 : ("Você é meu destaque", 10),
            5 : ("Você é meu sol" ,20),
            6 : ("Um novo cientista surge", 30),
            7 : ("Turing teria orgulho", 100),
            8 : ("Você é uma máquina",15),
            9 : ("Só acerta, acerta e acerta", 20),
            10 : ("Um passo por vez",15)
        }

        @staticmethod
        def level_achivemment(student: Student,new_leve: str) -> str:
            erro = 0
            match new_leve:
                case "Prodígio 1":
                    return (Gamefication.update_achivemment(student, 3, erro))[0]
                case "Destaque 1":
                    return (Gamefication.update_achivemment(student, 4, erro))[0]
                case "Estrela 1":
                    return (Gamefication.update_achivemment(student, 5, erro))[0]
            if student.score >= 900:
                return (Gamefication.update_achivemment(student, 5, erro)[0])

        @staticmethod
        def update_score(student: Student, score, erro: int) -> [str]:
            return_strs = []
            #Salva no banco de dados
            save_points_request = requests.put(f"https://edulors.azurewebsites.net/v1/gamification/score/{student.id}?score={score}",
                                  headers = student.token)
            save_points_json = save_points_request.json()
            #Verifica se deu tudo certo
            if save_points_request.status_code == 200:
                #Atualiza a pontuação
                student.score = save_points_json["data"]["score"]
                #Verifica se ele passou de nível e atualiza se preciso
                if save_points_json["data"]["new_level"] == True:
                    return_strs.append(f"Parabéns, você alcançou o nível: {save_points_json['data']['level']}")
                    student.level = save_points_json["data"]["level"]
                erro = 0
                #Avisar quantos pontos ele ganhou
                return_strs.append(f"Você ganhou {score} pontos no total \U0001F4C8")
                return return_strs
            else:
                return_strs.append(f"{save_points_json['msg']}, Código de erro: {save_points_request.status_code}\n\nPontuação não atualizada")
                if save_points_request.status_code == 401:
                    erro = 2
                else:
                    erro = 1
                return return_strs
            
        @staticmethod
        def update_achivemment(student: Student, achivment: int, erro: int) -> [str]:
            return_strs = []
            #Salva no banco de dados
            save_points_request = requests.put(
                 f"https://edulors.azurewebsites.net/v1/gamification/score/{student.id}?score={Gamefication.achivements[achivment][1]}&id_badge={achivment}",
                    headers = student.token)
            save_points_json = save_points_request.json()
            #Verifica se deu tudo certo
            if save_points_request.status_code == 200:
                #Atualiza as conquistas
                return_strs.append(f"BOA! Você desbloqueou a conquista: {save_points_json['data']['badges'][-1][1]} \n\n+{Gamefication.achivements[achivment][1]}pts \U0001F4AA")
                student.achivmments.append(save_points_json['data']['badges'][-1][1])
                #Atualiza a pontuação 
                student.score = save_points_json["data"]["score"]
                #Verifica se ele passou de nível e atualiza se preciso
                if save_points_json["data"]["new_level"] == "true":
                    student.level = save_points_json["data"]["level"]
                    return_strs.append(f"Parabéns, você chegou no nível {student.level}")
                erro = 0
                return return_strs
            else:
                if save_points_request.status_code == 401:
                    erro = 2
                else:
                    erro = 1 
                return return_strs.append(f"{save_points_json['msg']}, Código de erro: {save_points_request.status_code}\n\nPontuação não atualizada")