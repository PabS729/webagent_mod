from pydantic import BaseModel, ConfigDict

# 短期记忆，输入到LLM中的消息内容
# 其会总结长期记忆中的内容，并且输入到LLM中的消息内容只有两条
# 分别是：一个System Message 和 一个User Message（包含了长期记忆和当前浏览器的信息）
class ShotMemory:
	def __init__(self, system_message=None, 
              	state_message=None,
				resume_message=None,
               	path='./system_prompt.md'):
		if system_message:
			self.system_message = system_message
		else:
			self.system_message = self.get_system_message(path)
		if state_message:
			self.state_message = state_message
		else:
			self.state_message = ""
		if resume_message:
			self.resume_message = resume_message
		else:
			self.resume_message = ""
	
	def get_system_message(self, path="./system_prompt.md"):
		file_content = open(path, "r", encoding="utf-8").read()
		message = {
			"role": "system",
			"content": [{
				"type": "text",
				"text": file_content
			}]
		}
		return message

	def get_resume_message(self, resume_longhistory, resume_browserstate):
		resume_prompt = """
  		该任务是从上次执行中断时恢复的，下面我将提供给你上次任务中断时最后10次的动作的信息，
    	以及上次任务中断时浏览器的状态，你需要根据这些信息继续开始任务：
		上次任务中断时最后10次的动作的信息为：
		{longhistory}
		上次任务中断时浏览器的状态为：
		{browserstate}
		**这些信息可能在你执行完多次动作后都不再需要，但是其会一直保留供你参考。**
		如果你认为开的标签页太多（例如超过了20个），你可以关闭掉一些。
		当前正在执行任务的信息见后续信息。
    	"""
		content = [{
			"type": "text",
			"text": resume_prompt.format(longhistory=resume_longhistory, browserstate=resume_browserstate)
		}]
		message = {
			"role": "user",
			"content": content
		}
		return message
		
 	
	def create_message(self, role, text, images=None):
		content = [{
			"type": "text",
			"text": text
		}]
  
		if images:
			for image in images:
				content.append({
					"type": "image_url",
					"image_url": {
						"url": f"data:image/png;base64,{image}"
					}
				})
		message = {
			"role": role,
			"content": content
		}
		return message
	
	

# 记录Agent每一步操作，将其封装为对象
class HistoryItem(BaseModel):
	step_number: int | None = None
	evaluation_previous_goal: str | None = None
	memory: str | None = None
	next_goal: str | None = None
	action_results: str | None = None
	error: str | None = None
	system_message: str | None = None

	model_config = ConfigDict(arbitrary_types_allowed=True)

	def model_post_init(self, __context) -> None:
		"""Validate that error and system_message are not both provided"""
		if self.error is not None and self.system_message is not None:
			raise ValueError('Cannot have both error and system_message at the same time')

	def to_string(self) -> str:
		"""Get string representation of the history item"""
		step_str = f'step_{self.step_number}' if self.step_number is not None else 'step_unknown'

		if self.error:
			return f"""<{step_str}> \n {self.error} \n </{step_str}>"""
		elif self.system_message:
			return f"""<sys> \n {self.system_message} \n </sys>"""
		else:
			content_parts = [
				f'Evaluation of Previous Step: {self.evaluation_previous_goal}',
				f'Memory: {self.memory}',
				f'Next Goal: {self.next_goal}',
			]

			if self.action_results:
				content_parts.append(self.action_results)

			content = '\n'.join(content_parts)

			return f"""<{step_str}> \n {content} \n </{step_str}>"""

# 长期记忆，记录Agent的每一步的信息，并将长期记忆归纳入短期记忆中
class LongMemory:
	def __init__(self):
		self.history:list[HistoryItem] = []
	
	def add_item(self, item: HistoryItem):
		self.history.append(item)