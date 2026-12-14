import {useState} from 'react';
import "./App.css";

function App() {

  const [UsernameInput, setUsernameInput] = useState('');
  const [PasswordInput, setPasswordInput] = useState('');
  const [EmailInput, setEmailInput] = useState('');

  async function handleSubmit(e) {
    e.preventDefault();

    const user_pattern = /^[A-Za-z][A-Za-z0-9_.]{2,15}$/
    const pass_pattern = /^(?=.*[A-Z])(?=.*[a-z])(?=.*[0-9])(?=.*[!@#$%^&_.])[A-Za-z0-9!@#$%^&_.]{8,}$/
    const email_pattern = /^[a-zA-Z0-9_.+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$/

    if (!user_pattern.test(UsernameInput)){
      alert("Invalid Username")
      return
    }

    if (!pass_pattern.test(PasswordInput)){
      alert("Invalid Password")
      return
    }

    if (!email_pattern.test(EmailInput)){
      alert("Invalid Email")
      return
    }

    const form=e.currentTarget
    const formData = new FormData(form)
    const response = await fetch("http://localhost:5000/register",{
      method: "POST",
      body: formData
    })
    const data = await response.json()

    if (response.ok){
      alert(data.message)
    }

    else {
      alert(data.error)
    }
  }

  return (
    <>
      <div className="form-container">
        <form className="login-form" onSubmit={handleSubmit}>
          `<h2>Create Account</h2>
          <p className="form-subtitle">Register to get started</p>
          <div>
            <label>Username</label>
            <input name="username" type="text" value={UsernameInput} onChange={(e)=>{setUsernameInput(e.target.value)}}/>
          </div>

          <div>
            <label>Password</label>
            <input name="password" type="password" value={PasswordInput} onChange={(e)=>{setPasswordInput(e.target.value)}}/>
          </div>

          <div>
            <label>Email</label>
            <input name="email" type="email" value={EmailInput} onChange={(e)=>{setEmailInput(e.target.value)}}/>
          </div>

          <button type="Submit">Submit</button>
        </form>
      </div>
    </>
  )
}
export default App;